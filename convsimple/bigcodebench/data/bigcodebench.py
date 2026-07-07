import hashlib
import json
import os
from typing import Dict

from datasets import load_dataset

from bigcodebench.data.utils import (
    CACHE_DIR,
    completeness_check,
    get_dataset_metadata,
    make_cache,
    stream_jsonl,
)

BIGCODEBENCH_OVERRIDE_PATH = os.environ.get("BIGCODEBENCH_OVERRIDE_PATH", None)
BIGCODEBENCH_HF = "bigcode/bigcodebench"
BIGCODEBENCH_VERSION = "v0.1.0_hf"


def _ready_bigcodebench_path(mini=False, noextreme=False, version="default") -> str:
    if BIGCODEBENCH_OVERRIDE_PATH:
        return BIGCODEBENCH_OVERRIDE_PATH

    version = BIGCODEBENCH_VERSION if version == "default" else version
    url, path = get_dataset_metadata(
        "BigCodeBench", BIGCODEBENCH_VERSION, mini, noextreme
    )

    try:
        dataset = load_dataset(BIGCODEBENCH_HF, split=BIGCODEBENCH_VERSION)
        make_cache(url, dataset, path)
    except:
        make_cache(url, None, path, gh=True)

    return path


def get_bigcodebench(
    err_incomplete=True, mini=False, noextreme=False, version="default"
) -> Dict[str, Dict]:
    data_path = _ready_bigcodebench_path(
        mini=mini, noextreme=noextreme, version=version
    )
    data = {task["task_id"]: task for task in stream_jsonl(data_path)}
    if err_incomplete:
        completeness_check("BigCodeBench", data)

    return data


def get_bigcodebench_hash(mini=False, noextreme=False, version="default") -> str:
    data_path = _ready_bigcodebench_path(mini, noextreme, version="default")
    with open(data_path, "rb") as f:
        data = f.read()
    return hashlib.md5(data).hexdigest()