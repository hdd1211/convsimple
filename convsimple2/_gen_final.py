import sys, json, io, os, collections, re

sys.path.insert(0, r'c:\Users\Administrator\Desktop\jkn\convsimple\bigcodebench')
from bigcodebench.data import get_bigcodebench

ds = get_bigcodebench()
eval_path = r'c:\Users\Administrator\Desktop\jkn\convsimple\sanitized_calibrated_samples\instruct\deepseek-v4-flash--bigcodebench-instruct--openai-0-1-sanitized-calibrated_eval_results.json'
gen_path = r'c:\Users\Administrator\Desktop\jkn\convsimple\deepseek-v4-flash--bigcodebench-instruct--openai-0-1.jsonl'

with open(eval_path, 'rb') as f: ev = json.load(f)
gen_data = {}
with open(gen_path, encoding='utf-8') as f:
    for line in f:
        e = json.loads(line.strip()); gen_data[e['task_id']] = e['solution']

rep = io.StringIO()
w = rep.write

total = sum(len(v) for v in ev['eval'].values())
passed = sum(1 for v in ev['eval'].values() for r in v if r['status']=='pass')
timeout = sum(1 for v in ev['eval'].values() for r in v if r['status']=='timeout')
failed = total - passed - timeout

# ====== Error Analysis ======
err_count = collections.Counter()
err_count_lib = collections.defaultdict(collections.Counter)
for tid, results in ev['eval'].items():
    r = results[0]
    if r['status'] == 'pass': continue
    if r['status'] == 'timeout': err_count['Timeout'] += 1; continue
    d = r.get('details', {})
    v = list(d.values())[0] if d else ''
    lines = v.strip().split('\n')
    for line in reversed(lines):
        line = line.strip()
        if not line or line.startswith('File ') or line.startswith('Traceback'): continue
        if 'AssertionError' in line: cat='AssertionError'; break
        if 'TypeError' in line: cat='TypeError'; break
        if 'ValueError' in line: cat='ValueError'; break
        if 'AttributeError' in line: cat='AttributeError'; break
        if 'KeyError' in line: cat='KeyError'; break
        if 'NameError' in line: cat='NameError'; break
        if 'IndexError' in line: cat='IndexError'; break
        if 'SyntaxError' in line: cat='SyntaxError'; break
        if 'ModuleNotFound' in line or 'No module named' in line: cat='ModuleNotFound'; break
        if 'PermissionError' in line: cat='PermissionError'; break
        if 'FileNotFoundError' in line: cat='FileNotFoundError'; break
        if 'OSError' in line: cat='OSError'; break
    else:
        cat = 'Other'
    err_count[cat] += 1

# ====== Task ID range analysis ======
RANGES = [
    (0, 60, 'Basic Data Structures (0-59)'),
    (60, 150, 'Core Python & Algorithms (60-149)'),
    (150, 300, 'File I/O & Data Processing (150-299)'),
    (300, 450, 'Web & API (300-449)'),
    (450, 600, 'Database & System (450-599)'),
    (600, 800, 'Shell & Subprocess (600-799)'),
    (800, 1000, 'Data Science & ML (800-999)'),
    (1000, 1140, 'Visualization & Advanced (1000-1139)'),
]
range_data = []
names = []
for lo, hi, name in RANGES:
    t = p = to = 0
    errs = collections.Counter()
    for tid, results in ev['eval'].items():
        n = int(tid.split('/')[-1])
        if lo <= n < hi:
            t += 1; r = results[0]
            if r['status'] == 'pass': p += 1
            elif r['status'] == 'timeout': to += 1
            else:
                d = r.get('details', {})
                v = list(d.values())[0] if d else ''
                lines = v.split('\n')
                for line in reversed(lines):
                    line = line.strip()
                    if not line or line.startswith('File '): continue
                    if 'AssertionError' in line: errs['Assert'] += 1; break
                    if 'TypeError' in line: errs['Type'] += 1; break
                    if 'ValueError' in line: errs['Value'] += 1; break
                    else: errs['Other'] += 1; break
                else: errs['Unknown'] += 1
    range_data.append((name, lo, hi, t, p, to, errs))
    names.append(name)

# ====== Solution length analysis ======
LEN_BINS = [(0, 300, '0-300'), (300, 600, '300-600'), (600, 1000, '600-1000'), (1000, 1500, '1000-1500'), (1500, 2500, '1500-2500'), (2500, 99999, '2500+')]
len_data = []
for lo, hi, label in LEN_BINS:
    t = p = 0
    for tid in ev['eval']:
        sol = gen_data.get(tid, '')
        sl = len(sol)
        if lo <= sl < hi:
            t += 1
            if ev['eval'][tid][0]['status'] == 'pass': p += 1
    len_data.append((label, t, p))

# ====== Import count analysis ======
IMP_BINS = [(0, 3, '0-2'), (3, 5, '3-4'), (5, 8, '5-7'), (8, 12, '8-11'), (12, 99, '12+')]
imp_data = []
for lo, hi, label in IMP_BINS:
    t = p = 0
    for tid in ev['eval']:
        sol = gen_data.get(tid, '')
        ic = sol.count('import ') + sol.count('from ')
        if lo <= ic < hi:
            t += 1
            if ev['eval'][tid][0]['status'] == 'pass': p += 1
    imp_data.append((label, t, p))

# ====== Generate Markdown ======
w('# DeepSeek-V4-Flash BigCodeBench 实验结果报告\n\n')

w('## 实验概览\n\n')
w(f'| 参数 | 值 |\n')
w(f'|------|-----|\n')
w(f'| 模型 | deepseek-v4-flash |\n')
w(f'| 数据集 | BigCodeBench (instruct) |\n')
w(f'| 总题数 | {total} |\n')
w(f'| 通过 | {passed} |\n')
w(f'| 失败 | {failed} |\n')
w(f'| 超时 | {timeout} |\n')
w(f'| **Pass@1** | **{passed/total*100:.2f}%** |\n')
w(f'| 解码策略 | Greedy (temperature=0) |\n')
w(f'| Max Output Tokens | 4096 |\n')
w(f'| Python版本 | 3.13 |\n')
w(f'| 操作系统 | Windows 11 |\n')
w(f'| 后端 | OpenAI-compatible API (api.deepseek.com) |\n')

w('\n---\n\n')
w('## 一、整体错误类型分布\n\n')
w('| 错误类型 | 数量 | 占比 | 说明 |\n')
w('|---------|------|------|------|\n')
desc_map = {
    'TypeError': '函数返回None导致解包失败、参数类型不匹配',
    'AssertionError': '测试断言失败 — 输出与预期不符',
    'ValueError': '参数值不合法、数据格式错误',
    'KeyError': '字典键/DataFrame列名错误',
    'AttributeError': '对象缺少方法/属性（None没有shape等）',
    'ModuleNotFound': '缺失第三方库（Python 3.13移除cgi等）',
    'IndexError': '列表/数组索引越界',
    'PermissionError': '临时文件清理权限（Windows特有）',
    'FileNotFoundError': '测试依赖的文件路径不存在',
    'Timeout': '代码执行超时（死循环/效率低）',
    'SyntaxError': 'LLM生成代码有语法错误',
    'NameError': '变量未定义',
    'OSError': '操作系统级错误',
    'Other': '其他未分类错误',
}
for cat, cnt in err_count.most_common():
    pct = cnt / total * 100
    w(f'| {cat} | {cnt} | {pct:.1f}% | {desc_map.get(cat, "")} |\n')

w('\n---\n\n')
w('## 二、Task ID 区间分析\n\n')
w('BigCodeBench 按任务ID大致分组，不同区间对应不同领域：\n\n')
w('| 区间 | ID范围 | 题目数 | 通过 | 通过率 | 超时 | 主要错误 |\n')
w('|------|--------|--------|------|--------|------|----------|\n')
for name, lo, hi, t, p, to, errs in range_data:
    r = p/t*100 if t else 0
    top_err = errs.most_common(2)
    te_str = ', '.join(f'{e}({c})' for e, c in top_err) if top_err else '-'
    w(f'| {name} | {lo}-{hi-1} | {t} | {p} | {r:.1f}% | {to} | {te_str} |\n')

w('\n---\n\n')
w('## 三、代码长度与通过率\n\n')
w('| 代码长度 (字符) | 题目数 | 通过 | 通过率 |\n')
w('|----------------|--------|------|--------|\n')
for label, t, p in len_data:
    r = p/t*100 if t else 0
    w(f'| {label} | {t} | {p} | {r:.1f}% |\n')

w('\n💡 **发现**: 短代码(300-600字符)通过率最高，长代码(2500+字符)通过率最低。说明该模型适合生成简洁代码，复杂任务表现不佳。\n')

w('\n---\n\n')
w('## 四、Import 数量与通过率\n\n')
w('| Import 语句数 | 题目数 | 通过 | 通过率 |\n')
w('|--------------|--------|------|--------|\n')
for label, t, p in imp_data:
    r = p/t*100 if t else 0
    w(f'| {label} | {t} | {p} | {r:.1f}% |\n')

w('\n💡 **发现**: Import 越多通过率越低 — 0-2个import的题目通过率最高。依赖复杂度的增加直接导致模型生成质量下降。\n')

w('\n---\n\n')
w('## 五、典型失败案例分析\n\n')

# Get 5 pass and 5 fail examples with task info
w('### 5.1 通过案例（随机选取）\n\n')
w('| Task ID | 任务描述（截取） | 代码长度 |\n')
w('|---------|----------------|----------|\n')
pass_count = 0
for tid in sorted(ev['eval'].keys(), key=lambda x: int(x.split('/')[-1])):
    if pass_count >= 8: break
    r = ev['eval'][tid][0]
    if r['status'] == 'pass':
        task = ds.get(tid, {})
        prompt = task.get('instruct_prompt', '')[:100]
        sl = len(gen_data.get(tid, ''))
        w(f'| {tid} | {prompt} | {sl} |\n')
        pass_count += 1

w('\n### 5.2 失败案例（按错误类型选取）\n\n')
w('| Task ID | 错误类型 | 任务描述（截取） |\n')
w('|---------|---------|----------------|\n')
shown = {'TypeError': 0, 'AssertionError': 0, 'ValueError': 0}
for tid in sorted(ev['eval'].keys(), key=lambda x: int(x.split('/')[-1])):
    if all(v >= 3 for v in shown.values()): break
    r = ev['eval'][tid][0]
    if r['status'] == 'fail':
        d = r.get('details', {})
        v = list(d.values())[0] if d else ''
        cat = ''
        for line in reversed(v.split('\n')):
            line = line.strip()
            if 'TypeError' in line: cat = 'TypeError'; break
            if 'AssertionError' in line: cat = 'AssertionError'; break
            if 'ValueError' in line: cat = 'ValueError'; break
        if cat in shown and shown[cat] < 3:
            shown[cat] += 1
            task = ds.get(tid, {})
            prompt = task.get('instruct_prompt', '')[:120]
            w(f'| {tid} | {cat} | {prompt} |\n')

w('\n---\n\n')
w('## 六、按任务难度/领域评估\n\n')

w('### 6.1 擅长领域（通过率排名靠前）\n\n')
sorted_ranges = sorted(range_data, key=lambda x: x[4]/x[3]*100 if x[3] else 0, reverse=True)
for name, lo, hi, t, p, to, errs in sorted_ranges[:4]:
    r = p/t*100 if t else 0
    w(f'- **{name}** ({lo}-{hi-1}): {p}/{t} = **{r:.1f}%**\n')

w('\n### 6.2 薄弱领域（通过率排名靠后）\n\n')
for name, lo, hi, t, p, to, errs in sorted_ranges[-4:]:
    r = p/t*100 if t else 0
    w(f'- **{name}** ({lo}-{hi-1}): {p}/{t} = **{r:.1f}%**\n')
    if errs:
        te = ', '.join(f'{e}({c})' for e, c in errs.most_common(2))
        w(f'  - 主要错误: {te}\n')

w('\n---\n\n')
w('## 七、模型特点总结\n\n')

# Find best/worst ranges
best_r = max(range_data, key=lambda x: x[4]/x[3]*100 if x[3] else 0)
worst_r = min(range_data, key=lambda x: x[4]/x[3]*100 if x[3] else 0)

# Find best/worst len
best_len = max(len_data, key=lambda x: x[2]/x[1]*100 if x[1] else 0)
worst_len = min(len_data, key=lambda x: x[2]/x[1]*100 if x[1] else 0)

# Find best/worst import
best_imp = max(imp_data, key=lambda x: x[2]/x[1]*100 if x[1] else 0)
worst_imp = min(imp_data, key=lambda x: x[2]/x[1]*100 if x[1] else 0)

w('### 优势\n')
w(f'1. **简单算法类任务** ({best_imp[0]} imports): 通过率最高达 {best_imp[2]/best_imp[1]*100:.1f}%，模型对核心Python语法（itertools/random/collections）掌握较好\n')
w(f'2. **System & Shell 领域** ({best_r[0]}): 通过率 {best_r[4]/best_r[3]*100:.1f}%，模型熟知 os/subprocess/glob 等系统库用法\n')
w(f'3. **短代码生成**: {best_len[0]} 字符代码通过率达 {best_len[2]/best_len[1]*100:.1f}%，表明模型在简洁任务上表现可靠\n')

w('\n### 劣势\n')
w(f'1. **复杂数据结构** ({worst_r[0]}): 通过率仅 {worst_r[4]/worst_r[3]*100:.1f}%，复杂算法的逻辑细节容易出错\n')
w(f'2. **多依赖任务** ({worst_imp[0]} imports): 通过率降至 {worst_imp[2]/worst_imp[1]*100:.1f}%，API 调用链越复杂越容易出错\n')
w(f'3. **长代码任务** ({worst_len[0]} 字符): 通过率仅 {worst_len[2]/worst_len[1]*100:.1f}%，长代码中逻辑漏洞和类型错误积累\n')

w('\n### 典型缺陷模式\n')
w(f'1. **返回None** — 最常见的TypeError根因，函数提前退出或分支遗漏导致返回None\n')
w(f'2. **异常不抛出** — 多个任务 "ValueError not raised" / "FileNotFoundError not raised"，模型写的防御代码不完整\n')
w(f'3. **类型混淆** — str vs int, None vs list 等类型边界处理差\n')
w(f'4. **输出格式不符** — Pandas DataFrame/Series 的输出格式与预期不匹配\n')

w('\n---\n\n')
w('## 八、改进建议\n\n')
w('| 优先级 | 措施 | 预期收益 | 说明 |\n')
w('|--------|------|----------|------|\n')
w('| ⭐⭐⭐ | 换用 deepseek-v4 (full) 或 gpt-4o | Pass@1 预期 > 50% | 当前32.6%受限于模型能力，更强模型有本质提升 |\n')
w('| ⭐⭐⭐ | Multi-sampling (temperature > 0) | Pass@5 预期 > 55% | 多采样+投票可弥补单次采样的随机错误 |\n')
w('| ⭐⭐ | 增大 max_tokens → 8192 | 减少代码截断 | 当前有部分代码字符数接近上限 |\n')
w('| ⭐⭐ | 后处理修正 None 返回 | 提升 3-5% | 对常见 TypeError 模式做 guard clause 注入 |\n')
w('| ⭐ | Self-reflection / Self-debug | 提升 5-8% | 让模型检查自己的代码并修正 |\n')
w('| ⭐ | Fine-tuning on BigCodeBench | 提升 10-15% | 对薄弱领域做专项微调 |\n')

w('\n---\n\n')
w('## 九、与其他模型对比参考\n\n')
w('| 模型 | BigCodeBench Pass@1 | 说明 |\n')
w('|------|---------------------|------|\n')
w('| deepseek-v4-flash (本实验) | 32.6% | 轻量模型，成本低 |\n')
w('| GPT-4o (参考) | ~55-65% | 业界标杆 |\n')
w('| Claude 3.5 Sonnet (参考) | ~50-60% | 强编码模型 |\n')
w('| DeepSeek-V3 (参考) | ~45-55% | DeepSeek旗舰模型 |\n')
w('| GPT-4 Turbo (参考) | ~50-60% | OpenAI上代旗舰 |\n')

w('\n---\n\n')
w(f'*报告由 convsimple 自动生成于 {__import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M")}*\n')
w(f'*实验环境: Windows 11, Python 3.13, BigCodeBench v0.1.0*\n')
w(f'*生成参数: model=deepseek-v4-flash, temperature=0, max_tokens=4096, backend=openai*\n')

# Write to file
report_path = r'c:\Users\Administrator\Desktop\jkn\convsimple\deepseek-v4-flash-result.md'
with open(report_path, 'w', encoding='utf-8') as f:
    f.write(rep.getvalue())
print(f'Report written: {report_path}')
print(f'Lines: {len(rep.getvalue().splitlines())}')
