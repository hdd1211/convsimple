import itertools
import multiprocessing
import os
import sys
import time
import types
import unittest
from multiprocessing import Array, Manager, Value
from typing import Any, Dict, List, Tuple, Union

import numpy as np

from bigcodebench.eval._special_oracle import _poly
from bigcodebench.eval.utils import (
    create_tempdir,
    reliability_guard,
    safe_environment,
    swallow_io,
    time_limit,
)


def compatible_eval_result(results: Dict) -> Dict:
    for task_results in results["eval"].values():
        if "files" in task_results and "nfiles" not in task_results:
            task_results["nfiles"] = len(task_results.pop("files"))
    return results


def estimate_pass_at_k(
    num_samples: Union[int, List[int], np.ndarray],
    num_correct: Union[List[int], np.ndarray],
    k: int,
) -> np.ndarray:
    def estimator(n: int, c: int, k: int) -> float:
        if n - c < k:
            return 1.0
        return 1.0 - np.prod(1.0 - k / np.arange(n - c + 1, n + 1))

    if isinstance(num_samples, int):
        num_samples_it = itertools.repeat(num_samples, len(num_correct))
    else:
        assert len(num_samples) == len(num_correct)
        num_samples_it = iter(num_samples)

    return np.array(
        [estimator(int(n), int(c), k) for n, c in zip(num_samples_it, num_correct)]
    )


PASS = "pass"
FAIL = "fail"
TIMEOUT = "timeout"

_SUCCESS = 0
_FAILED = 1
_TIMEOUT = 2
_UNKNOWN = 3

_mapping = {_SUCCESS: PASS, _FAILED: FAIL, _TIMEOUT: TIMEOUT, _UNKNOWN: None}


def is_floats(x) -> bool:
    if isinstance(x, float):
        return True
    if isinstance(x, (list, tuple)):
        return all(isinstance(i, float) for i in x)
    if isinstance(x, np.ndarray):
        return x.dtype == np.float64 or x.dtype == np.float32
    return False


def unsafe_execute(
    entry_point: str,
    code: str,
    test_code: str,
    timeout: float,
    stat,  # Value
    details,  # Array
):
    # Workaround Python 3.13 Windows bug: asyncio import crashes in
    # multiprocessing subprocess due to subprocess.Popen.__init_subclass__
    # triggering "code must be code, not str" TypeError.
    import subprocess as _sp_fix
    if not hasattr(_sp_fix, '_convsimple_patched'):
        _orig_init_subclass = _sp_fix.Popen.__init_subclass__
        def _patched_init_subclass(cls, **kwargs):
            try:
                return _orig_init_subclass(cls, **kwargs)
            except TypeError:
                pass
        _sp_fix.Popen.__init_subclass__ = classmethod(_patched_init_subclass)
        _sp_fix._convsimple_patched = True

    with safe_environment(), create_tempdir():
        import builtins
        import os
        import shutil

        # Workaround Python 3.13 Windows bug: swallow_io replaces
        # subprocess.Popen with a plain function. When asyncio later
        # does "class Popen(subprocess.Popen)" inside exec(), CPython
        # 3.13 crashes with "code must be code, not str".
        # Pre-import unittest.mock so it's cached in sys.modules
        # before swallow_io patches subprocess.
        try:
            import unittest.mock
        except TypeError:
            pass

        rmtree = shutil.rmtree
        rmdir = os.rmdir
        chdir = os.chdir
        maximum_memory_bytes = 1024 * 1024 * 1024 # 1GB memory limit
        reliability_guard(maximum_memory_bytes=maximum_memory_bytes)
        module_name = "__test__"
        new_module = types.ModuleType(module_name)
        new_module.__dict__.update(
            {
                "__builtins__": builtins,
                "__file__": f"{module_name}.py",
                "__package__": None,
                "__doc__": None,
                "sys": sys,
                "os": os,
                "environ": os.environ,
            }
        )

        try:
            full_code = code + "\n" + test_code

            with swallow_io():
                # Python 3.13 on Windows: write code to a temp file to avoid
                # "code must be code, not str" in multiprocessing subprocess.
                tmp_path = os.path.join(os.getcwd(), f"{module_name}.py")
                with open(tmp_path, "w", encoding="utf-8") as _f:
                    _f.write(full_code)
                with open(tmp_path, "rb") as _f:
                    co = compile(_f.read(), tmp_path, "exec")
                exec(co, new_module.__dict__)
                sys.modules[module_name] = new_module
                TestCases = getattr(new_module, "TestCases")
                loader = unittest.TestLoader()
                suite = loader.loadTestsFromTestCase(TestCases)
                test_result = unittest.TestResult()
                start_time = time.time()
                with time_limit(timeout):
                    suite.run(test_result)

            issues = test_result.failures + test_result.errors
            for test, trace in issues:
                details[test.id().split(".")[-1]] = trace
            stat.value = _SUCCESS
        except BaseException as e:
            import traceback
            details["ALL"] = traceback.format_exc()
            stat.value = _FAILED
        shutil.rmtree = rmtree
        os.rmdir = rmdir
        os.chdir = chdir


def untrusted_check(
    code: str,
    test_code: str,
    entry_point: str,
    min_time_limit: float = 2.0,
    gt_time_limit: float = 2.0,
) -> Tuple[str, np.ndarray]:
    time_limit_val = max(min_time_limit, gt_time_limit)
    timeout = 2.0  # Force 2 seconds timeout per task
    stat = Value("i", _UNKNOWN)
    
    with Manager() as manager:
        details = manager.dict()

        p = multiprocessing.Process(
            target=unsafe_execute,
            args=(
                entry_point,
                code,
                test_code,
                timeout,
                stat,
                details,
            ),
        )
        p.start()
        p.join(timeout=timeout + 1)
        if p.is_alive():
            try:
                p.terminate()
            except OSError:
                pass
            time.sleep(0.1)
        if p.is_alive():
            try:
                p.kill()
            except OSError:
                pass
            time.sleep(0.1)

        stat_val = stat.value
        details_dict = dict(details)

    stat = _mapping[stat_val]
    details = details_dict

    if not stat:
        stat = TIMEOUT
    if stat == PASS:
        if details:
            stat = FAIL

    return stat, details


def evaluate_files(
    files: List[str],
    inputs: List,
    entry_point: str,
    min_time_limit: float = 0.1,
    gt_time_limit_factor: float = 2.0,
) -> List[Tuple[str, List[bool]]]:
    ret = []
    files = sorted(files, key=lambda x: int(x.split("/")[-1].split(".")[0]))
    for file in files:
        code = open(file, "r").read()
        stat, det = untrusted_check(
            code,
            inputs,
            entry_point,
        )
        ret.append((stat, det.tolist()))
    return ret