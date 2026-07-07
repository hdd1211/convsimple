import json

# Load eval results  
eval_path = r'c:\Users\Administrator\Desktop\jkn\convsimple\sanitized_calibrated_samples\instruct\deepseek-v4-flash--bigcodebench-instruct--openai-0-1-sanitized-calibrated_eval_results.json'
with open(eval_path) as f:
    eval_data = json.load(f)

# Load sanitized solutions
sol_path = r'c:\Users\Administrator\Desktop\jkn\convsimple\sanitized_calibrated_samples\instruct\deepseek-v4-flash--bigcodebench-instruct--openai-0-1-sanitized-calibrated.jsonl'
sol_data = {}
with open(sol_path) as f:
    for line in f:
        e = json.loads(line.strip())
        sol_data[e['task_id']] = e['solution']

# Compare PASS vs "code must be code" FAIL
pass_codes = []
code_fail_codes = []
other_fail_codes = []

for task_id, results in eval_data['eval'].items():
    for r in results:
        s = r['status']
        d = r.get('details', {})
        first = list(d.values())[0] if d else ''
        sol = sol_data.get(task_id, '')
        
        if s == 'pass':
            pass_codes.append((task_id, sol))
        elif 'code must be code' in first:
            code_fail_codes.append((task_id, sol, first))
        elif 'Traceback' in first:
            other_fail_codes.append((task_id, sol))

print(f'PASS: {len(pass_codes)}, CODE_FAIL: {len(code_fail_codes)}, OTHER_FAIL: {len(other_fail_codes)}')
print()

# Analyze: do code_fail tasks have something pass tasks don't?
# Check imports patterns
for label, items in [('PASS', pass_codes[:5]), ('CODE_FAIL', code_fail_codes[:5])]:
    print(f'=== {label} samples ===')
    for tid, sol in items[:3]:
        lines = sol.strip().split('\n')
        num_lines = len(lines)
        # count import lines
        import_lines = sum(1 for l in lines if l.startswith('import ') or l.startswith('from '))
        # check if multi-line
        has_multiline = any('"""' in l or "'''" in l for l in lines)
        print(f'  {tid}: lines={num_lines}, imports={import_lines}, multiline={has_multiline}')
        print(f'    first: {lines[0][:60]}')
        if len(lines) > 1:
            print(f'    second: {lines[1][:60]}')
    print()
