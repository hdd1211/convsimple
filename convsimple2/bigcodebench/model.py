import json
import os
from abc import ABC, abstractmethod
from typing import List
from warnings import warn
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError

import openai

from bigcodebench.gen.util import openai_request

EOS = [
    "<|endoftext|>",
    "<|endofmask|>",
    "</s>",
    "\nif __name__",
    "\ndef main(",
    "\nprint(",
]

_message_lengths = []

def get_and_reset_message_lengths():
    lengths = list(_message_lengths)
    _message_lengths.clear()
    return lengths


class DecoderBase(ABC):
    def __init__(
        self,
        name: str,
        batch_size: int = 1,
        temperature: float = 0.8,
        max_new_tokens: int = 81920,
        dtype: str = "bfloat16",
        trust_remote_code: bool = False,
        max_model_len: int = None,
        quantization: str = None,
    ) -> None:
        print("Initializing a decoder model: {} ...".format(name))
        self.name = name
        self.batch_size = batch_size
        self.temperature = temperature
        self.eos = EOS
        self.skip_special_tokens = False
        self.max_new_tokens = max_new_tokens
        self.dtype = dtype
        self.trust_remote_code = trust_remote_code
        self.max_model_len = max_model_len
        self.quantization = quantization

    @abstractmethod
    def codegen(
        self, prompt: str, do_sample: bool = True, num_samples: int = 200
    ) -> List[str]:
        pass

    @abstractmethod
    def is_direct_completion(self) -> bool:
        pass

    def __repr__(self) -> str:
        return self.name

    def __str__(self) -> str:
        return self.name


class OpenAIChatDecoder(DecoderBase):
    def __init__(self, name: str, base_url=None, api_key=None, max_message_length=None, **kwargs) -> None:
        super().__init__(name, **kwargs)
        self.client = openai.OpenAI(api_key=api_key, base_url=base_url)
        self.max_message_length = max_message_length or 110000

    def codegen(
        self, prompt: str, do_sample: bool = True, num_samples: int = 200
    ) -> List[str]:
        if do_sample:
            assert self.temperature > 0, "Temperature must be positive for sampling"
        batch_size = min(self.batch_size, num_samples)

        fmt = "json_object" if self.name == "gpt-4-1106-preview" else "text"
        if fmt == "json_object":
            message = r'Please complete the following code snippet by generating JSON like {"code": ""}'
        else:
            message = r"Please generate self-contained code to complete the following problem:"

        message += f"\n```python\n{prompt.strip()}\n```"

        max_len = getattr(self, "max_message_length", None)
        if max_len and len(message) > max_len:
            original_len = len(message)
            message = message[:max_len]
            print(f"[WARN] Message truncated from {original_len} to {max_len} chars for task")

        _message_lengths.append(len(message))

        kwargs = {}
        if fmt == "json_object":
            kwargs["response_format"] = {"type": "json_object"}

        ret = openai_request.make_auto_request(
            self.client,
            message=message,
            model=self.name,
            max_tokens=self.max_new_tokens,
            temperature=self.temperature,
            n=batch_size,
            **kwargs,
        )

        outputs = []
        if not hasattr(ret, "choices"):
            print(f"[ERROR] Invalid response from API: {type(ret).__name__}")
            return [""]
        for item in ret.choices:
            content = item.message.content
            if fmt == "json_object":
                try:
                    json_data = json.loads(content)
                    if json_data.get("code", None) is not None:
                        outputs.append(prompt + "\n" + json_data["code"])
                        continue
                    print(f"'code' field not found in: {json_data}")
                except Exception as e:
                    print(e)
            outputs.append(content)

        return outputs

    def is_direct_completion(self) -> bool:
        return False


class OllamaDecoder(DecoderBase):
    def __init__(self, name: str, base_url=None, codegen_timeout=120, max_message_length=None, **kwargs) -> None:
        super().__init__(name, **kwargs)
        try:
            import ollama as _ollama
        except ImportError:
            raise ImportError(
                "ollama package is required for Ollama backend. Install it with: pip install ollama"
            )
        host = None
        if base_url and not base_url.rstrip("/").endswith("/v1"):
            host = base_url
        http_timeout = codegen_timeout + 10
        self._client = _ollama.Client(host=host, timeout=http_timeout) if host else _ollama.Client(timeout=http_timeout)
        self.codegen_timeout = codegen_timeout
        self.max_message_length = max_message_length or 110000

    def codegen(
        self, prompt: str, do_sample: bool = True, num_samples: int = 200
    ) -> List[str]:
        if do_sample:
            assert self.temperature > 0, "Temperature must be positive for sampling"
        batch_size = min(self.batch_size, num_samples)

        message = r"Please generate self-contained code to complete the following problem:"
        message += f"\n```python\n{prompt.strip()}\n```"

        max_len = getattr(self, "max_message_length", None)
        if max_len and len(message) > max_len:
            original_len = len(message)
            message = message[:max_len]
            print(f"[WARN] Message truncated from {original_len} to {max_len} chars for task")

        _message_lengths.append(len(message))

        def _chat():
            options = {"enable_thinking": False}
            if do_sample:
                options["temperature"] = self.temperature
            return self._client.chat(
                model=self.name,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant good at coding."},
                    {"role": "user", "content": message},
                ],
                options=options,
                stream=False,
            )

        outputs = []
        for _ in range(batch_size):
            executor = ThreadPoolExecutor(max_workers=1)
            response = None
            try:
                future = executor.submit(_chat)
                response = future.result(timeout=self.codegen_timeout)
                outputs.append(response.message.content)
            except FuturesTimeoutError:
                print(f"[TIMEOUT] Code generation exceeded {self.codegen_timeout}s, skipping this sample")
                outputs.append("")
                executor.shutdown(wait=False)
            except Exception as e:
                print(f"[Ollama Error] {e}")
                outputs.append("")
                executor.shutdown(wait=False)
            else:
                executor.shutdown(wait=True)

        return outputs

    def is_direct_completion(self) -> bool:
        return False


def make_model(
    model: str,
    backend: str,
    dataset: str = "bigcodebench",
    batch_size: int = 1,
    temperature: float = 0.0,
    tp=1,
    base_url=None,
    api_key=None,
    trust_remote_code=False,
    max_model_len=None,
    dtype=None,
    quantization=None,
):
    if backend == "openai":
        if max_model_len is not None:
            max_new_tokens = max_model_len - 1400
        else:
            max_new_tokens = 81920
        return OpenAIChatDecoder(
            name=model,
            batch_size=batch_size,
            temperature=temperature,
            max_new_tokens=max_new_tokens,
            base_url=base_url,
            api_key=api_key,
        )
    elif backend == "ollama":
        return OllamaDecoder(
            name=model,
            batch_size=batch_size,
            temperature=temperature,
            max_new_tokens=81920,
            base_url=base_url,
        )
    else:
        raise NotImplementedError(f"Backend '{backend}' is not supported. Available: openai, ollama.")