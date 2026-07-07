import json, sys, os
sys.path.insert(0, r'c:\Users\Administrator\Desktop\jkn\convsimple\bigcodebench')

from bigcodebench.data import get_bigcodebench
from bigcodebench.eval import untrusted_check

# Get BigCodeBench/0 dataset entry
dataset = get_bigcodebench()
task = dataset['BigCodeBench/0']
test_code = task['test']

# Load sanitized solution
samples_path = r'c:\Users\Administrator\Desktop\jkn\convsimple\sanitized_calibrated_samples\instruct\deepseek-v4-flash--bigcodebench-instruct--openai-0-1-sanitized-calibrated.jsonl'
with open(samples_path) as f:
    for line in f:
        entry = json.loads(line.strip())
        if entry['task_id'] == 'BigCodeBench/0':
            code = entry['solution']
            break

print('code[:200]:', repr(code[:200]))
print('test_code[:200]:', repr(test_code[:200]))
print()

# Run untrusted_check
stat, details = untrusted_check(code, test_code, task['entry_point'])
print('status:', stat)
print('details:', dict(details))
