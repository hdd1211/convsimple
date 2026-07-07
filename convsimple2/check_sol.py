import json

path = r'c:\Users\Administrator\Desktop\jkn\convsimple\sanitized_calibrated_samples\instruct\deepseek-v4-flash--bigcodebench-instruct--openai-0-1-sanitized-calibrated.jsonl'
with open(path) as f:
    for line in f:
        e = json.loads(line.strip())
        if e['task_id'] in ['BigCodeBench/0', 'BigCodeBench/5', 'BigCodeBench/6', 'BigCodeBench/12', 'BigCodeBench/13']:
            sol = e['solution']
            lines = sol.split('\n')
            pass_lines = [(i, l.strip()[:60]) for i, l in enumerate(lines) if l.strip() == 'pass']
            print(f'{e["task_id"]}: len={len(sol)}, pass_lines={pass_lines}')
            # Show first 5 lines
            for i, l in enumerate(lines[:5]):
                print(f'  L{i}: {l[:80]}')
            print()
