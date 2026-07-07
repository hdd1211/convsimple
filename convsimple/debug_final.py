import json, sys

# Load solution and BigCodeBench test for task 0
sol_path = r'c:\Users\Administrator\Desktop\jkn\convsimple\sanitized_calibrated_samples\instruct\deepseek-v4-flash--bigcodebench-instruct--openai-0-1-sanitized-calibrated.jsonl'

with open(sol_path) as f:
    for line in f:
        e = json.loads(line.strip())
        if e['task_id'] == 'BigCodeBench/0':
            code = e['solution']
            break

# The test code from BigCodeBench dataset for task 0
# We need to find it - it was likely embedded by the calibrate step
# Actually the calibrate replaces ```python\n    with ```python\n<complete_prompt>    
# So the solution just contains the function code, not the test

# Let's just try to exec the code with some basic patterns that BigCodeBench tests use
import types, unittest, sys as sys_mod, os as os_mod
import builtins

module_name = "__test__"
new_module = types.ModuleType(module_name)
new_module.__dict__.update({
    "__builtins__": builtins,
    "__file__": f"{module_name}.py",
    "__package__": None,
    "__doc__": None,
    "sys": sys_mod,
    "os": os_mod,
    "environ": os_mod.environ,
})

# Just exec the code
try:
    exec(code, new_module.__dict__)
    print('exec OK')
    func = new_module.__dict__.get('task_func')
    print('task_func:', func)
    if func:
        result = func([1, 2, 3])
        print('result:', result)
except Exception as e:
    print(f'exec FAILED: {type(e).__name__}: {e}')
    import traceback
    traceback.print_exc()
