import json, sys, multiprocessing, types, unittest, builtins, os, traceback

multiprocessing.set_start_method('spawn', force=True)

# Load solution for BigCodeBench/0  
sol_path = r'c:\Users\Administrator\Desktop\jkn\convsimple\sanitized_calibrated_samples\instruct\deepseek-v4-flash--bigcodebench-instruct--openai-0-1-sanitized-calibrated.jsonl'
with open(sol_path) as f:
    for line in f:
        e = json.loads(line.strip())
        if e['task_id'] == 'BigCodeBench/0':
            code = e['solution']
            break

# Same test code as BigCodeBench task 0 (simplified)
test_code = """
class TestCases(unittest.TestCase):
    def test_basic(self):
        result = task_func([1, 2, 3])
        self.assertIsInstance(result, float)
"""

def worker(code_str, test_str):
    module_name = "__test__"
    new_module = types.ModuleType(module_name)
    new_module.__dict__.update({
        "__builtins__": builtins,
        "__file__": f"{module_name}.py",
        "__package__": None,
        "__doc__": None,
        "sys": sys,
        "os": os,
        "environ": os.environ,
    })
    try:
        full_code = code_str + "\n" + test_str
        exec(full_code, new_module.__dict__)
        sys.modules[module_name] = new_module
        TestCases = getattr(new_module, "TestCases")
        loader = unittest.TestLoader()
        suite = loader.loadTestsFromTestCase(TestCases)
        result = unittest.TestResult()
        suite.run(result)
        print(f'MP OK: failures={len(result.failures)} errors={len(result.errors)}')
    except Exception as ex:
        print(f'MP FAILED: {ex}')
        traceback.print_exc()

if __name__ == '__main__':
    p = multiprocessing.Process(target=worker, args=(code, test_code))
    p.start()
    p.join()
    print('main done')
