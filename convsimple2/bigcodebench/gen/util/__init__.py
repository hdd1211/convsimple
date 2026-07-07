import sys
import time
import types
import unittest

from bigcodebench.eval.utils import (
    create_tempdir,
    reliability_guard,
    safe_environment,
    swallow_io,
    time_limit,
)


def trusted_exec(code, test_code, task_id):
    """Execute trusted code in place."""

    with create_tempdir():
        import builtins
        import os
        import shutil

        rmtree = shutil.rmtree
        rmdir = os.rmdir
        chdir = os.chdir
        module_name = "__test__"
        new_module = types.ModuleType(module_name)
        maximum_memory_bytes = None
        reliability_guard(maximum_memory_bytes=maximum_memory_bytes)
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

        full_code = code + "\n" + test_code

        exec(full_code, new_module.__dict__)
        sys.modules[module_name] = new_module
        TestCases = getattr(new_module, "TestCases")
        loader = unittest.TestLoader()
        suite = loader.loadTestsFromTestCase(TestCases)
        test_result = unittest.TestResult()
        start = time.time()
        with safe_environment(), swallow_io():
            suite.run(test_result)
        for test, trace in test_result.failures + test_result.errors:
            print(trace)
        shutil.rmtree = rmtree
        os.rmdir = rmdir
        os.chdir = chdir
        assert (
            len(test_result.failures + test_result.errors) == 0
        ), f"{task_id} failed with errors: {test_result.errors} and failures: {test_result.failures}"

        return time.time() - start


def trusted_check_exec(code, inputs):
    """Check trusted_exec success."""
    try:
        with time_limit(seconds=120):
            trusted_exec(code, inputs)
    except Exception:
        return False
    return True