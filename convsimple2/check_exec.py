import sys, os, json

# Strip approach: can we just exec the solution+test directly?
sol_path = r'c:\Users\Administrator\Desktop\jkn\convsimple\sanitized_calibrated_samples\instruct\deepseek-v4-flash--bigcodebench-instruct--openai-0-1-sanitized-calibrated.jsonl'

# Load BigCodeBench/0 solution
with open(sol_path) as f:
    for line in f:
        e = json.loads(line.strip())
        if e['task_id'] == 'BigCodeBench/0':
            code = e['solution']
            break

# The "code must be code" error must be from somewhere in the full pipeline
# Let's check the eval/__init__.py's unsafe_execute very carefully

sys.path.insert(0, r'c:\Users\Administrator\Desktop\jkn\convsimple\bigcodebench')
import importlib
spec = importlib.util.spec_from_file_location("ev", r"c:\Users\Administrator\Desktop\jkn\convsimple\bigcodebench\eval\__init__.py")
mod = importlib.util.module_from_spec(spec)

# Just check the source file
with open(r'c:\Users\Administrator\Desktop\jkn\convsimple\bigcodebench\eval\__init__.py') as f:
    src = f.read()

# Find the exec line
for i, line in enumerate(src.split('\n')):
    if 'exec(' in line:
        print(f'Line {i+1}: {line}')
