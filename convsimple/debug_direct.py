import json, sys, os
sys.path.insert(0, r'c:\Users\Administrator\Desktop\jkn\convsimple\bigcodebench')

sol_path = r'c:\Users\Administrator\Desktop\jkn\convsimple\sanitized_calibrated_samples\instruct\deepseek-v4-flash--bigcodebench-instruct--openai-0-1-sanitized-calibrated.jsonl'
with open(sol_path) as f:
    for line in f:
        e = json.loads(line.strip())
        if e['task_id'] == 'BigCodeBench/0':
            code = e['solution']
            break

print('Loading dataset...')
from bigcodebench.data import get_bigcodebench
dataset = get_bigcodebench()
problem = dataset['BigCodeBench/0']

# Now run unsafe_execute directly in main process (not subprocess)
from multiprocessing import Manager, Value
from bigcodebench.eval import _SUCCESS, _FAILED, _mapping
from bigcodebench.eval import unsafe_execute
import traceback

stat = Value('i', 3)  # _UNKNOWN
manager = Manager()
details = manager.dict()

print('Running unsafe_execute directly (main process)...')
try:
    unsafe_execute(
        problem['entry_point'],
        code,
        problem['test'],
        120,
        stat,
        details,
    )
    print('No exception!')
    print('stat.value:', stat.value)
    print('details:', dict(details))
except Exception as ex:
    print(f'Exception: {ex}')
    traceback.print_exc()

print('Done')
