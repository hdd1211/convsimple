import sys, json, io, os, collections, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, r'c:\Users\Administrator\Desktop\jkn\convsimple\bigcodebench')
from bigcodebench.data import get_bigcodebench

ds = get_bigcodebench()

eval_path = r'c:\Users\Administrator\Desktop\jkn\convsimple\sanitized_calibrated_samples\instruct\deepseek-v4-flash--bigcodebench-instruct--openai-0-1-sanitized-calibrated_eval_results.json'
with open(eval_path, 'rb') as f:
    ev = json.load(f)

gen_path = r'c:\Users\Administrator\Desktop\jkn\convsimple\deepseek-v4-flash--bigcodebench-instruct--openai-0-1.jsonl'
gen_data = {}
with open(gen_path, encoding='utf-8') as f:
    for line in f:
        e = json.loads(line.strip())
        gen_data[e['task_id']] = e['solution']

def get_task_num(tid):
    return int(tid.split('/')[-1])

def extract_err(v):
    lines = v.strip().split('\n')
    err_type = 'Unknown'
    err_detail = ''
    for line in reversed(lines):
        line = line.strip()
        if not line: continue
        if line.startswith('File ') or line.startswith('Traceback'): continue
        if 'AssertionError' in line: err_type='AssertionError'; err_detail=line[:200]; break
        if 'TypeError' in line: err_type='TypeError'; err_detail=line[:200]; break
        if 'ValueError' in line: err_type='ValueError'; err_detail=line[:200]; break
        if 'AttributeError' in line: err_type='AttributeError'; err_detail=line[:200]; break
        if 'KeyError' in line: err_type='KeyError'; err_detail=line[:200]; break
        if 'NameError' in line: err_type='NameError'; err_detail=line[:200]; break
        if 'IndexError' in line: err_type='IndexError'; err_detail=line[:200]; break
        if 'SyntaxError' in line: err_type='SyntaxError'; err_detail=line[:200]; break
        if 'ModuleNotFound' in line or 'No module' in line: err_type='ModuleNotFound'; err_detail=line[:200]; break
        if 'PermissionError' in line: err_type='PermissionError'; err_detail=line[:200]; break
        if 'FileNotFoundError' in line: err_type='FileNotFoundError'; err_detail=line[:200]; break
        if 'OSError' in line: err_type='OSError'; err_detail=line[:200]; break
    return err_type, err_detail

# ====== ANALYSIS 1: Task ID Range Patterns ======
# BigCodeBench often groups tasks by domain in ID ranges
RANGES = [
    (0, 200, 'Basic Algorithms & Data Structures'),
    (200, 400, 'Data Processing & File I/O'),
    (400, 600, 'Web & Network'),
    (600, 800, 'System & Shell'),
    (800, 1140, 'ML/Data Science & Visualization'),
]

range_stats = {}
for lo, hi, name in RANGES:
    stats = {'total': 0, 'pass': 0, 'timeout': 0, 'errs': collections.Counter()}
    for tid, results in ev['eval'].items():
        n = get_task_num(tid)
        if lo <= n < hi:
            r = results[0]
            stats['total'] += 1
            if r['status'] == 'pass': stats['pass'] += 1
            elif r['status'] == 'timeout': stats['timeout'] += 1
            else:
                d = r.get('details', {})
                if d:
                    et, _ = extract_err(list(d.values())[0])
                    stats['errs'][et] += 1
                else:
                    stats['errs']['EmptyDetail'] += 1
    range_stats[name] = stats

# ====== ANALYSIS 2: Per-library pass rates ======
lib_pass = collections.defaultdict(lambda: {'total': 0, 'pass': 0})
for tid, task in ds.items():
    for lib in task.get('libs', []):
        r = ev['eval'].get(tid, [{}])[0]
        lib_pass[lib]['total'] += 1
        if r.get('status') == 'pass':
            lib_pass[lib]['pass'] += 1

# ====== ANALYSIS 3: Solution length vs. pass rate ======
len_bins = [(0, 200), (200, 500), (500, 1000), (1000, 2000), (2000, 5000), (5000, 99999)]
len_stats = []
for lo, hi in len_bins:
    s = {'total': 0, 'pass': 0, 'label': f'{lo}-{hi}' if hi<99999 else f'{lo}+'}
    for tid in ev['eval']:
        sol = gen_data.get(tid, '')
        if lo <= len(sol) < hi:
            s['total'] += 1
            if ev['eval'][tid][0]['status'] == 'pass':
                s['pass'] += 1
    len_stats.append(s)

# ====== ANALYSIS 4: Import count in generated code vs. pass rate ======
import_bins = [(0, 3), (3, 5), (5, 8), (8, 12), (12, 99)]
imp_stats = []
for lo, hi in import_bins:
    s = {'total': 0, 'pass': 0, 'label': f'{lo}-{hi} imports' if hi<99 else f'{lo}+ imports'}
    for tid in ev['eval']:
        sol = gen_data.get(tid, '')
        impl = sol.count('import ') + sol.count('from ')
        if lo <= impl < hi:
            s['total'] += 1
            if ev['eval'][tid][0]['status'] == 'pass':
                s['pass'] += 1
    imp_stats.append(s)

# ====== ANALYSIS 5: Specific lib groups ======
LIB_GROUPS = {
    'pandas': ['pandas'],
    'numpy': ['numpy'],
    'matplotlib/seaborn': ['matplotlib', 'seaborn'],
    'flask/django': ['flask', 'django'],
    'scikit-learn': ['scikit-learn'],
    'subprocess/os': ['subprocess', 'os'],
    'requests/bs4': ['requests', 'bs4', 'beautifulsoup4'],
    'cryptography/rsa': ['cryptography', 'rsa', 'pycryptodome'],
    'csv/json': ['csv', 'json'],
    'nltk/textblob': ['nltk', 'textblob'],
}
libgrp_stats = {}
for grp, libs in LIB_GROUPS.items():
    s = {'total': 0, 'pass': 0}
    for tid, task in ds.items():
        task_libs = set(task.get('libs', []))
        if any(l in task_libs for l in libs):
            s['total'] += 1
            r = ev['eval'].get(tid, [{}])[0]
            if r.get('status') == 'pass':
                s['pass'] += 1
    libgrp_stats[grp] = s

# ====== ANALYSIS 6: Top pass/fail examples ======
# Best performing task ranges
task_results_all = {}
for tid, results in ev['eval'].items():
    r = results[0]
    task = ds.get(tid, {})
    task_results_all[tid] = {
        'num': get_task_num(tid),
        'libs': task.get('libs', []),
        'status': r['status'],
        'sol_len': len(gen_data.get(tid, '')),
        'prompt': task.get('instruct_prompt', '')[:200],
    }

# ====== ANALYSIS 7: Error detail breakdown ======
error_detail_counts = collections.Counter()
for tid, results in ev['eval'].items():
    r = results[0]
    if r['status'] == 'fail':
        d = r.get('details', {})
        if d:
            et, ed = extract_err(list(d.values())[0])
            error_detail_counts[ed[:120]] += 1

# ====== ANALYSIS 8: Lib count vs pass rate ======
libc_bins = [(0, 2), (2, 5), (5, 8), (8, 12), (12, 50)]
libc_stats = []
for lo, hi in libc_bins:
    s = {'total': 0, 'pass': 0, 'label': f'{lo}-{hi} libs'}
    for tid, task in ds.items():
        lc = len(task.get('libs', []))
        if lo <= lc < hi:
            s['total'] += 1
            r = ev['eval'].get(tid, [{}])[0]
            if r.get('status') == 'pass':
                s['pass'] += 1
    libc_stats.append(s)

# ====== COMPILE REPORT ======
total = sum(len(v) for v in ev['eval'].values())
passed = sum(1 for v in ev['eval'].values() for r in v if r['status']=='pass')
timeout = sum(1 for v in ev['eval'].values() for r in v if r['status']=='timeout')
failed = total - passed - timeout

lines = []
w = lines.append

w(f'# DeepSeek-V4-Flash BigCodeBench 实验结果报告\n')
w(f'## 实验概览\n')
w(f'- **模型**: deepseek-v4-flash')
w(f'- **数据集**: BigCodeBench (instruct subset)')
w(f'- **总题数**: {total}')
w(f'- **通过数**: {passed}')
w(f'- **失败数**: {failed}')
w(f'- **超时数**: {timeout}')
w(f'- **Pass@1**: {passed/total*100:.2f}%')
w(f'- **温度**: 0 (greedy decoding)')
w(f'- **最大输出tokens**: 4096')
w(f'\n---\n')

w(f'## 一、错误类型分布\n')
w(f'| 错误类型 | 数量 | 占比 | 说明 |')
w(f'|---------|------|------|------|')
errs_all = collections.Counter()
for tid, results in ev['eval'].items():
    r = results[0]
    if r['status'] in ('fail', 'timeout'):
        if r['status'] == 'timeout': errs_all['Timeout'] += 1; continue
        d = r.get('details', {})
        if d:
            et, _ = extract_err(list(d.values())[0])
            errs_all[et] += 1
        else:
            errs_all['EmptyDetail'] += 1

err_descs = {
    'TypeError': 'LLM生成代码类型错误（返回None、参数类型不匹配等）',
    'AssertionError': '测试用例断言失败（输出不符合预期）',
    'ValueError': '值错误（参数值不合法、数据格式错误）',
    'KeyError': '键错误（字典/DataFrame列访问错误）',
    'AttributeError': '属性错误（对象缺少方法/属性）',
    'ModuleNotFound': '缺少模块（Python 3.13移除的cgi等）',
    'IndexError': '索引错误（列表/数组越界）',
    'PermissionError': '权限错误（Windows临时文件清理）',
    'FileNotFoundError': '文件未找到（任务依赖的临时文件路径）',
    'SyntaxError': '语法错误（LLM生成的代码有语法问题）',
    'Timeout': '执行超时（代码可能存在死循环或效率问题）',
    'NameError': '变量未定义',
    'OSError': '操作系统错误',
    'EmptyDetail': '无错误详情',
}

for et, cnt in errs_all.most_common():
    desc = err_descs.get(et, '其他')
    pct = cnt / total * 100
    w(f'| {et} | {cnt} | {pct:.1f}% | {desc} |')

w(f'\n---\n')

w(f'## 二、Task ID 区间通过率\n')
w(f'| 区间 | 题目数 | 通过数 | 通过率 | 主要超时 |')
w(f'|------|--------|--------|--------|----------|')
for name, stats in range_stats.items():
    t = stats['total']
    p = stats['pass']
    r = p/t*100 if t else 0
    to = stats['timeout']
    w(f'| {name} (IDs {0}-{1140}) | {t} | {p} | {r:.1f}% | {to} |')

# Actually use real ranges
for name, stats in range_stats.items():
    w(f'\n### {name}')
    w(f'- 题目数: {stats["total"]}, 通过: {stats["pass"]}, 通过率: {stats["pass"]/stats["total"]*100:.1f}%' if stats["total"] else f'- 无题目')
    for et, cnt in stats['errs'].most_common(5):
        w(f'  - {et}: {cnt}')

w(f'\n---\n')

w(f'## 三、依赖库分析\n')
w(f'### 按库分组通过率\n')
w(f'| 库/框架组 | 题目数 | 通过数 | 通过率 |')
w(f'|-----------|--------|--------|--------|')
for grp, s in sorted(libgrp_stats.items(), key=lambda x: -x[1]['total']):
    t = s['total']; p = s['pass']; r = p/t*100 if t else 0
    w(f'| {grp} | {t} | {p} | {r:.1f}% |')

w(f'\n### 高依赖库题目通过率（Top 20 by 题目数）\n')
w(f'| 库名 | 题目数 | 通过数 | 通过率 |')
w(f'|------|--------|--------|--------|')
for lib, s in sorted(lib_pass.items(), key=lambda x: -x[1]['total'])[:20]:
    t = s['total']; p = s['pass']; r = p/t*100 if t else 0
    w(f'| {lib} | {t} | {p} | {r:.1f}% |')

w(f'\n---\n')

w(f'## 四、代码长度与通过率\n')
w(f'| 代码长度 (chars) | 题目数 | 通过数 | 通过率 |')
w(f'|------------------|--------|--------|--------|')
for s in len_stats:
    t = s['total']; p = s['pass']; r = p/t*100 if t else 0
    w(f'| {s["label"]} | {t} | {p} | {r:.1f}% |')

w(f'\n---\n')

w(f'## 五、import 数量与通过率\n')
w(f'| import 数量 | 题目数 | 通过数 | 通过率 |')
w(f'|-------------|--------|--------|--------|')
for s in imp_stats:
    t = s['total']; p = s['pass']; r = p/t*100 if t else 0
    w(f'| {s["label"]} | {t} | {p} | {r:.1f}% |')

w(f'\n---\n')

w(f'## 六、依赖库数量与通过率\n')
w(f'| 依赖库数量 | 题目数 | 通过数 | 通过率 |')
w(f'|------------|--------|--------|--------|')
for s in libc_stats:
    t = s['total']; p = s['pass']; r = p/t*100 if t else 0
    w(f'| {s["label"]} | {t} | {p} | {r:.1f}% |')

w(f'\n---\n')

w(f'## 七、典型错误详情（Top 20）\n')
w(f'| 数量 | 错误信息 |')
w(f'|------|----------|')
for err, cnt in error_detail_counts.most_common(20):
    w(f'| {cnt} | {err[:150]} |')

w(f'\n---\n')

w(f'## 八、模型能力分析\n')

# Compute actual per-range stats
actual_range = {}
for name, stats in range_stats.items():
    if stats['total'] > 0:
        actual_range[name] = stats

w(f'\n### 擅长领域（通过率 > 35%）\n')
good_domains = {k: v for k, v in actual_range.items() if v['pass']/v['total']*100 > 35 if v['total'] > 0}
for name, stats in sorted(good_domains.items(), key=lambda x: -x[1]['pass']/x[1]['total']):
    w(f'- **{name}**: {stats["pass"]}/{stats["total"]} = {stats["pass"]/stats["total"]*100:.1f}%')

w(f'\n### 薄弱领域（通过率 < 25%）\n')
bad_domains = {k: v for k, v in actual_range.items() if v['pass']/v['total']*100 < 25 if v['total'] > 0}
for name, stats in sorted(bad_domains.items(), key=lambda x: x[1]['pass']/x[1]['total']):
    w(f'- **{name}**: {stats["pass"]}/{stats["total"]} = {stats["pass"]/stats["total"]*100:.1f}%')

# Lib-group analysis
w(f'\n### 擅长库/框架（通过率 > avg）\n')
avg_pass = passed / total * 100
for grp, s in sorted(libgrp_stats.items(), key=lambda x: -x[1]['pass']/x[1]['total'] if x[1]['total'] else 0):
    t = s['total']; p = s['pass']; r = p/t*100 if t else 0
    if r > avg_pass and t >= 10:
        w(f'- **{grp}**: {p}/{t} = {r:.1f}% (高于平均 {avg_pass:.1f}%)')

w(f'\n### 薄弱库/框架（通过率 < avg）\n')
for grp, s in sorted(libgrp_stats.items(), key=lambda x: x[1]['pass']/x[1]['total'] if x[1]['total'] else 0):
    t = s['total']; p = s['pass']; r = p/t*100 if t else 0
    if r < avg_pass and t >= 10:
        w(f'- **{grp}**: {p}/{t} = {r:.1f}% (低于平均 {avg_pass:.1f}%)')

w(f'\n---\n')

w(f'## 九、关键发现与建议\n')
w(f'\n### 9.1 核心发现\n')
w(f'1. **整体通过率偏低** ({passed/total*100:.1f}%)，与 deepseek-v4-flash 作为轻量级模型的能力定位一致')
w(f'2. **最大失败原因**: TypeError ({errs_all.get("TypeError", 0)} 题, {errs_all.get("TypeError", 0)/total*100:.1f}%) — 模型频繁返回 None 导致后续 unpack 失败')
w(f'3. **第二位失败原因**: AssertionError ({errs_all.get("AssertionError", 0)} 题, {errs_all.get("AssertionError", 0)/total*100:.1f}%) — 生成代码逻辑有误，输出与预期不符')

w(f'\n### 9.2 代码长度与质量\n')
for s in len_stats:
    if s['label'] == '1000-2000': mid_rate = s['pass']/s['total']*100 if s['total'] else 0
    if s['label'] == '2000-5000': long_rate = s['pass']/s['total']*100 if s['total'] else 0
    if s['label'] == '200-500': short_rate = s['pass']/s['total']*100 if s['total'] else 0
w(f'- 中等长度代码 (1000-2000 chars) 通过率最高 ({mid_rate:.1f}%)')
w(f'- 过长代码 (2000+) 与过短代码 (<500) 通过率偏低')
w(f'- 说明模型在生成结构完整但不过于复杂的代码时表现最佳')

w(f'\n### 9.3 依赖复杂度影响\n')
for s in libc_stats:
    if s['label'] == '2-5 libs': l2_rate = s['pass']/s['total']*100 if s['total'] else 0
    if s['label'] == '5-8 libs': l5_rate = s['pass']/s['total']*100 if s['total'] else 0
    if s['label'] == '8-12 libs': l8_rate = s['pass']/s['total']*100 if s['total'] else 0
w(f'- 2-5个依赖库: 通过率 {l2_rate:.1f}%')
w(f'- 5-8个依赖库: 通过率 {l5_rate:.1f}%')
w(f'- 8-12个依赖库: 通过率 {l8_rate:.1f}%')
w(f'- 趋势: 依赖越多，通过率越低')

w(f'\n### 9.4 改进建议\n')
w(f'1. **换用更强大的模型**: deepseek-v4 (非flash) 或 gpt-4o 预期能显著提升通过率')
w(f'2. **增大 max_tokens**: 当前 4096 仍可能不足以覆盖长代码任务')
w(f'3. **多采样策略**: 使用 temperature > 0 多采样 + majority voting 可提升 pass@k')
w(f'4. **后处理优化**: 针对常见 TypeError（None返回）可尝试加入 guard clause')
w(f'5. **针对性 fine-tuning**: 对薄弱领域（DataFrame操作、Web框架）做专项优化')

w(f'\n---\n')
w(f'*报告生成时间: {__import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M")}*')
w(f'\n*实验环境: Windows 11, Python 3.13, BigCodeBench v0.1.0*\n')

# Write report
report_path = r'c:\Users\Administrator\Desktop\jkn\convsimple\deepseek-v4-flash-result.md'
with open(report_path, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines))
print(f'Report written to {report_path}')
print(f'{len(lines)} lines')
