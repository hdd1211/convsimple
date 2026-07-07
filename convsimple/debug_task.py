import json, sys, os
sys.path.insert(0, r'c:\Users\Administrator\Desktop\jkn\convsimple\bigcodebench')

from bigcodebench.data import get_bigcodebench

# Get a "code must be code" failing task
dataset = get_bigcodebench()
task = dataset['BigCodeBench/0']

print('task_id:', task['task_id'])
print('entry_point:', task['entry_point'])
print()
print('=== test code ===')
print(task['test'])
print()
print('=== instruct_prompt (first 300) ===')
print(task['instruct_prompt'][:300])
