import json

eval_path = r'c:\Users\Administrator\Desktop\jkn\convsimple\sanitized_calibrated_samples\instruct\deepseek-v4-flash--bigcodebench-instruct--openai-0-1-sanitized-calibrated_eval_results.json'
with open(eval_path) as f:
    eval_data = json.load(f)

# Show full details for a "code must be code" case
# Let's look at BigCodeBench/0 which was in the earlier results
r = eval_data['eval']['BigCodeBench/0'][0]
print('BigCodeBench/0:')
print('status:', r['status'])
print('details:')
for k, v in r['details'].items():
    print(f'  [{k}]:')
    for line in v.split('\n')[:20]:
        print(f'    {line}')
print()

# Now check all failures with 'code must be code'
code_fail_count = 0
for task_id, results in eval_data['eval'].items():
    for r in results:
        if r['status'] == 'fail':
            detail_lines = []
            for v in r['details'].values():
                detail_lines.append(v)
            full_text = '\n'.join(detail_lines)
            if 'code must be code' in full_text:
                code_fail_count += 1

print(f'total fails with "code must be code" in details: {code_fail_count}')
