import sys, os
sys.path.insert(0, r'c:\Users\Administrator\Desktop\jkn\convsimple\bigcodebench')

# Clear pyc
for root, dirs, files in os.walk(r'c:\Users\Administrator\Desktop\jkn\convsimple\bigcodebench'):
    for d in dirs:
        if d == '__pycache__':
            import shutil
            shutil.rmtree(os.path.join(root, d))

# Run evaluate directly for just BigCodeBench/0  
from bigcodebench.data import get_bigcodebench

import multiprocessing
multiprocessing.set_start_method('spawn', force=True)

dataset = get_bigcodebench()
problem = dataset['BigCodeBench/0']
 
import json
samples_path = r'c:\Users\Administrator\Desktop\jkn\convsimple\sanitized_calibrated_samples\instruct\deepseek-v4-flash--bigcodebench-instruct--openai-0-1-sanitized-calibrated.jsonl'
with open(samples_path) as f:
    for line in f:
        entry = json.loads(line.strip())
        if entry['task_id'] == 'BigCodeBench/0':
            solution = entry['solution']
            break

from bigcodebench.eval import untrusted_check

print('Testing BigCodeBench/0...')
stat, details = untrusted_check(solution, problem['test'], problem['entry_point'])
print('status:', stat)
for k, v in dict(details).items():
    print(f'  {k}:')
    for line in v.split('\n'):
        print(f'    {line}')
