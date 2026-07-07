import json

eval_path = r'c:\Users\Administrator\Desktop\jkn\convsimple\sanitized_calibrated_samples\instruct\deepseek-v4-flash--bigcodebench-instruct--openai-0-1-sanitized-calibrated_eval_results.json'
with open(eval_path) as f:
    eval_data = json.load(f)

count = 0
for task_id, results in eval_data['eval'].items():
    for r in results:
        if r['status'] == 'fail':
            d = r.get('details', {})
            v = d.get('ALL', '')
            if 'code must be code' in v:
                count += 1
            elif 'must be code' in v:
                count += 1
                if count <= 3:
                    print(f'  MUST_BE_CODE, task={task_id}, ALL={repr(v[:100])}')

print(f'\nTotal: {count}')

# Also count ALL non-empty details
non_empty = sum(1 for results in eval_data['eval'].values() 
                for r in results 
                if r['status']=='fail' and r.get('details',{}).get('ALL',''))
print(f'Non-empty ALL details: {non_empty}')

# Show first 5 failures with non-empty ALL
shown = 0
for task_id, results in eval_data['eval'].items():
    for r in results:
        if r['status']=='fail':
            d = r.get('details',{})
            v = d.get('ALL','')
            if v:
                shown += 1
                if shown <= 5:
                    print(f'{task_id}: ALL={repr(v[:120])}')
print(f'Total non-empty shown: {shown}')
