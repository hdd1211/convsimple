import time

import openai
from openai.types.chat import ChatCompletion


def make_request(
    client: openai.Client,
    message: str,
    model: str,
    max_tokens: int = 512,
    temperature: float = 1,
    n: int = 1,
    **kwargs
) -> ChatCompletion:
    system_msg = "You are a helpful assistant good at coding."
    if (
        kwargs.get("response_format", None)
        and kwargs["response_format"]["type"] == "json_object"
    ):
        system_msg = "You are a helpful assistant designed to output JSON."

    return client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_msg},
            {"role": "user", "content": message},
        ],
        max_tokens=max_tokens,
        temperature=temperature,
        n=n,
        **kwargs
    )


def make_auto_request(*args, max_retries=5, **kwargs) -> ChatCompletion:
    ret = None
    attempt = 0
    while ret is None:
        try:
            attempt += 1
            ret = make_request(*args, **kwargs)
            if not hasattr(ret, "choices"):
                print(f"[ERROR] Unexpected response type: {type(ret).__name__}. Response: {str(ret)[:500]}")
                ret = None
                time.sleep(2)
        except openai.RateLimitError:
            print("Rate limit exceeded. Waiting...")
            time.sleep(5)
        except openai.APIConnectionError:
            print("API connection error. Waiting...")
            time.sleep(5)
        except openai.APIError as e:
            print(f"[APIError] {e}")
            time.sleep(3)
        except Exception as e:
            print("Unknown error. Waiting...")
            print(e)
            time.sleep(1)
        if ret is None and attempt >= max_retries:
            raise RuntimeError(f"Failed after {max_retries} retries")
    return ret