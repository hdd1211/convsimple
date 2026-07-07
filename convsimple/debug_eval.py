import json, sys
sys.path.insert(0, r'c:\Users\Administrator\Desktop\jkn\convsimple\bigcodebench')

# Load sanitized solution for BigCodeBench/0
samples_path = r'c:\Users\Administrator\Desktop\jkn\convsimple\sanitized_calibrated_samples\instruct\deepseek-v4-flash--bigcodebench-instruct--openai-0-1-sanitized-calibrated.jsonl'
with open(samples_path) as f:
    for line in f:
        entry = json.loads(line.strip())
        if entry['task_id'] == 'BigCodeBench/0':
            code = entry['solution']
            break

print('Code length:', len(code))
print('Code first 300 chars:')
print(code[:300])
print('---END---')
print()

# Check for the "pass" statement
lines = code.split('\n')
for i, l in enumerate(lines):
    stripped = l.strip()
    if stripped == 'pass':
        indent = len(l) - len(l.lstrip())
        prev = lines[i-1] if i > 0 else 'N/A'
        nxt = lines[i+1] if i+1 < len(lines) else 'N/A'
        print(f'Line {i}: "pass" at indent={indent}')
        print(f'  prev: {prev}')
        print(f'  next: {nxt}')
        break
else:
    print('NO "pass" statement found')

# Try to exec the code locally
print('\n--- Trying exec ---')
try:
    d = {}
    exec(code, d)
    print('exec OK, keys:', list(d.keys()))
except Exception as e:
    print(f'exec FAILED: {e}')
