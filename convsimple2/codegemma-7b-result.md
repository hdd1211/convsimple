# CodeGemma-7B-IT BigCodeBench 实验结果报告

## 实验概览

| 参数 | 值 |
|------|-----|
| 模型 | google/codegemma-7b-it |
| 参数量 | 7B |
| 数据集 | BigCodeBench (instruct subset, 1140 tasks) |
| 通过 | 366 |
| 失败 | 770 |
| 超时 | 4 |
| **Pass@1** | **32.11%** |
| 解码策略 | Greedy (temperature=0) |
| 后端 | vllm |
| Python 版本 | 3.13 |
| 操作系统 | Windows 11 |

---

## 一、三模型对比总览

| 指标 | CodeGemma-7B | deepseek-v4-flash | GPT-4o |
|------|-------------|-------------------|--------|
| **Pass@1** | **32.11%** | 32.63% | 50.79% |
| 通过数 | 366 | 372 | 579 |
| 超时数 | 4 | 20 | 7 |
| 参数量 | **7B** | ~200B (MoE) | ~1.7T |
| 主要错误 | AssertionError | TypeError | AssertionError |

> 💡 **核心发现**: CodeGemma-7B 仅 7B 参数，但 Pass@1 (32.11%) 几乎持平 deepseek-v4-flash (32.63%)。
> 虽然两个模型总通过率相近，但**错误构成完全不同**——CodeGemma 偏向"代码能跑但结果不对"，
> Flash 偏向"代码跑不起来"。这反映了两种不同的模型训练策略。

---

## 二、错误类型分布

| 错误类型 | CodeGemma-7B | Flash | GPT-4o | 特征 |
|---------|-------------|-------|--------|------|
| AssertionError | **401 (35.2%)** | 260 (22.8%) | 354 (31.1%) | 逻辑/输出错误 |
| ValueError | **102 (8.9%)** | 40 (3.5%) | 67 (5.9%) | 数据格式/参数错误 |
| AttributeError | **69 (6.1%)** | 17 (1.5%) | 20 (1.8%) | API/方法名错误 |
| TypeError | 68 (6.0%) | **373 (32.7%)** | 49 (4.3%) | 类型/None错误 |
| KeyError | 41 (3.6%) | 17 (1.5%) | 20 (1.8%) | 键名/列名错误 |
| Other | 40 (3.5%) | 7 (0.6%) | 18 (1.6%) | 杂项 |
| FileNotFoundError | 19 (1.7%) | 6 (0.5%) | 11 (1.0%) | 文件路径 |
| IndexError | 14 (1.2%) | 9 (0.8%) | 6 (0.5%) | 索引越界 |
| NameError | 8 (0.7%) | 1 (0.1%) | 0 | 变量名错误 |
| OSError | 6 (0.5%) | 2 (0.2%) | 3 (0.3%) | 系统错误 |
| Timeout | 4 (0.4%) | 20 (1.8%) | 7 (0.6%) | 超时 |
| PermissionError | 1 (0.1%) | 10 (0.9%) | 3 (0.3%) | 权限 |

```
CodeGemma-7B 错误分布 (占比)
███████████████████████████████████████ AssertionError 35.2%
█████████ ValueError 8.9%
██████ AttributeError 6.1%
██████ TypeError 6.0%
████ KeyError 3.6%
███ Other 3.5%
██ FileNotFoundError 1.7%
█ IndexError 1.2%
```

### 错误特征对比图

```
TypeError 占比:
Flash:   ████████████████████████████████ 32.7%  ← 代码跑不起来
GPT-4o:  ████ 4.3%
CM-7B:   ██████ 6.0%

AssertionError 占比:
Flash:   ██████████████████████ 22.8%
GPT-4o:  ███████████████████████████████ 31.1%
CM-7B:   ███████████████████████████████████ 35.2% ← 代码跑了但不对

ValueError 占比:
Flash:   ███ 3.5%
GPT-4o:  █████ 5.9%
CM-7B:   ████████ 8.9% ← 数据格式错误多
```

---

## 三、Task ID 区间分析

| 区间 | ID 范围 | 题目数 | 通过 | 通过率 | vs Flash | vs GPT-4o | 主要领域 |
|------|---------|--------|------|--------|----------|-----------|----------|
| 基础数据结构 | 0-59 | 60 | 24 | **40.0%** | +13.3pp | -20.0pp | 列表/字典/元组 |
| 核心算法 | 60-149 | 90 | 25 | **27.8%** | +1.1pp | -15.5pp | itertools/random |
| 文件与数据处理 | 150-299 | 150 | 44 | **29.3%** | +6.6pp | -15.4pp | JSON/CSV/文件 |
| Web & API | 300-449 | 150 | 53 | **35.3%** | +4.6pp | -15.4pp | Flask/Django |
| 数据库与系统 | 450-599 | 150 | 39 | **26.0%** | -8.0pp | -26.0pp | SQL/FS |
| Shell 与子进程 | 600-799 | 200 | 72 | **36.0%** | -3.5pp | -22.5pp | subprocess/os |
| 数据科学 | 800-999 | 200 | 70 | **35.0%** | -6.5pp | -15.5pp | pandas/numpy |
| 可视化与进阶 | 1000-1139 | 140 | 39 | **27.9%** | ±0.0pp | -18.5pp | matplotlib |

### 可视化图表

```
50% ┤
    ┤
40% ┤  ██             ██             ██  ██
    ┤  ██  ██         ██         ██  ██  ██             CodeGemma-7B
30% ┤  ██  ██  ██      ██  ██      ██  ██  ██      ██
    ┤  ██  ██  ██      ██  ██      ██  ██  ██      ██
20% ┤  ██  ██  ██      ██  ██      ██  ██  ██      ██
    ┤  ██  ██  ██      ██  ██      ██  ██  ██      ██
10% ┤  ██  ██  ██      ██  ██      ██  ██  ██      ██
    └──────────────────────────────────────────────────
      基础   算法  文件IO  Web   DB   Shell DataSci 可视化
```

> 💡 CodeGemma-7B 在**基础数据结构**（40%）和 **Web & Shell** 领域相对较好。
> 但在**数据库与系统**（26.0%）和**数据科学**（35.0%）明显弱于 Flash。
> 整体来看，CodeGemma 对各领域的表现更均匀（都在 26%-40%），没有特别极端的高低分。

---

## 四、代码长度与通过率

| 代码长度 (字符) | 题目数 | 通过 | 通过率 |
|----------------|--------|------|--------|
| 0-300 | 2 | 0 | 0.0% |
| 300-600 | 43 | 18 | **41.9%** |
| 600-1000 | 309 | 126 | **40.8%** |
| 1000-1500 | 407 | 133 | **32.7%** |
| 1500-2500 | 332 | 82 | **24.7%** |
| 2500+ | 47 | 7 | **14.9%** |

> 💡 与 Flash 趋势一致：短代码通过率高，长代码通过率低。CodeGemma 在 600-1000 字符区间通过率 40.8%，
> 略低於 Flash (46.1%)，但在 1000-1500 区间两者接近 (32.7% vs 35.6%)。

---

## 五、典型错误分析

### 5.1 Top 错误详情

| 数量 | 错误信息 |
|------|---------|
| 40 | `AssertionError: False is not true` — 输出值与预期不符 |
| 11 | `AssertionError: ValueError not raised` — 异常未正确抛出 |
| 9 | `AssertionError: expected call not found.` — mock 断言失败 |
| 7 | `AssertionError: DataFrame are different` — DataFrame 结构偏差 |
| 6 | `TypeError: expected string or bytes-like object` — re 操作收到非字符串 |
| 5 | `ValueError: too many values to unpack (expected 2)` — 返回值数量不匹配 |
| 5 | `AssertionError: Exception not raised` — 异常处理缺失 |
| 4 | `AttributeError: 'dict' object has no attribute 'columns'` — 字典当DataFrame用 |
| 4 | `AttributeError: type object 'datetime.datetime' has no attribute 'timedelta'` — API混淆 |
| 3 | `TypeError: int() argument must be a ... not 'tuple'` — 参数类型错误 |
| 3 | `ValueError: Expected 2D array, got 1D array` — scikit-learn维度错误 |
| 3 | `AttributeError: 'TfidfVectorizer' object has no attribute 'get_feature_names'` — sklearn版本API差异 |
| 3 | `TypeError: unhashable type: 'list'` — 列表作为dict键 |

### 5.2 独特错误模式

CodeGemma-7B 有几种独特的高频错误：

1. **API 混淆** — `datetime.datetime.timedelta` 混淆了 `datetime.timedelta` 与 `datetime.datetime` 的层级关系
2. **sklearn API 版本差异** — `TfidfVectorizer.get_feature_names()` 已在新版改为 `get_feature_names_out()`
3. **字典/DataFrame 混淆** — 频繁将 `dict` 当 `pd.DataFrame` 用 (`.columns` 属性缺失)
4. **正则 TypeError** — `re` 模块收到非字符串输入的频率较高

---

## 六、模型能力评估

### 6.1 擅长领域（通过率 ≥ 35%）

| 领域 | 通过率 | 原因分析 |
|------|--------|---------|
| **基础数据结构** (0-59) | **40.0%** | 纯Python操作，7B模型完全够用 |
| **Web & API** (300-449) | **35.3%** | 网络请求模式较固定 |
| **Shell 与子进程** (600-799) | **36.0%** | subprocess 模式简单 |
| **数据科学** (800-999) | **35.0%** | 基础pandas/numpy操作 |

### 6.2 薄弱领域（通过率 < 30%）

| 领域 | 通过率 | 原因分析 |
|------|--------|---------|
| **数据库与系统** (450-599) | **26.0%** | SQL/ORM操作复杂，7B能力不足 |
| **核心算法** (60-149) | **27.8%** | 复杂算法逻辑 |
| **可视化与进阶** (1000-1139) | **27.9%** | matplotlib高维API调用 |
| **文件与数据处理** (150-299) | **29.3%** | 异常处理要求高 |

### 6.3 典型缺陷模式

1. **逻辑不精确** (401 AssertionError) — 输出值"差不多"但不精确匹配
2. **API 版本混淆** — sklearn/datetime 等库的新旧API混用
3. **类型边界错误** — `dict` vs `DataFrame`、`list` vs `array` 边界不清
4. **异常处理缺失** — "ValueError not raised" / "Exception not raised" 合计 16 次
5. **DataFrame 结构偏差** — columns/index/dtype 等细节与预期不符

---

## 七、三模型对比矩阵

### 7.1 通过率对比

| 区间 | CodeGemma-7B | Flash | GPT-4o | CM-7B vs Flash | CM-7B vs GPT-4o |
|------|-------------|-------|--------|----------------|-----------------|
| 基础数据结构 | 40.0% | 26.7% | 60.0% | **+13.3** | -20.0 |
| 核心算法 | 27.8% | 26.7% | 43.3% | +1.1 | -15.5 |
| 文件IO | 29.3% | 22.7% | 44.7% | **+6.6** | -15.4 |
| Web & API | 35.3% | 30.7% | 50.7% | +4.6 | -15.4 |
| 数据库 | 26.0% | 34.0% | 52.0% | **-8.0** | -26.0 |
| Shell | 36.0% | 39.5% | 58.5% | -3.5 | -22.5 |
| 数据科学 | 35.0% | 41.5% | 50.5% | **-6.5** | -15.5 |
| 可视化 | 27.9% | 27.9% | 46.4% | ±0.0 | -18.5 |
| **总体** | **32.11%** | **32.63%** | **50.79%** | -0.5 | -18.7 |

> CodeGemma-7B 优势在基础数据结构 (+13.3pp vs Flash)、文件IO (+6.6pp)、Web (+4.6pp)。
> 弱势在数据库 (-8.0pp)、数据科学 (-6.5pp)。

### 7.2 错误类型对比

| 错误类型 | CodeGemma-7B | Flash | GPT-4o |
|---------|-------------|-------|--------|
| TypeError | **6.0%** | 32.7% ⚠️ | 4.3% |
| AssertionError | **35.2%** ⚠️ | 22.8% | 31.1% |
| ValueError | **8.9%** ⚠️ | 3.5% | 5.9% |
| AttributeError | **6.1%** ⚠️ | 1.5% | 1.8% |
| KeyError | 3.6% | 1.5% | 1.8% |

### 7.3 模型画像

```
            代码完整性          逻辑精密度         API准确性
            (低TypeError=好)    (低Assertion=好)  (低AttrError=好)

GPT-4o      ████████████ 95.7%  ████████ 68.9%    ██████████ 98.2%
Flash       ██████ 67.3%        ██████████ 77.2%  ███████████ 98.5%
CM-7B       ██████████ 94.0%    ██████ 64.8%      ████████ 93.9%
              ↑ Flash的唯一优势    ↑ CM-7B最弱项     ↑ CM-7B有API版本混淆
```

---

## 八、小模型的价值分析

CodeGemma-7B 只有 **7B 参数**（约 Flash 的 3.5%，GPT-4o 的 0.4%），但取得了 **32.11%** 的 Pass@1，几乎与 Flash 持平。这说明：

### 8.1 优势场景

- ✅ **基础 Python 编程** — 甚至超过 Flash 13pp
- ✅ **本地部署** — 7B 模型可在消费级硬件运行
- ✅ **低延迟** — 小模型推理速度快
- ✅ **成本极低** — 无需 API 调用费用
- ✅ **代码完整性好** — 不像 Flash 那样频繁返回 None

### 8.2 劣势场景

- ❌ **复杂库API** — sklearn/pandas 高级用法掌握不足
- ❌ **数据库/SQL** — 结构化查询能力弱
- ❌ **精确匹配** — 输出值与预期的细微差异多
- ❌ **API版本知识** — 训练数据中的API可能已过时

### 8.3 成本效益对比

| 模型 | Pass@1 | 相对成本 | 性价比 (Pass/成本) |
|------|--------|---------|-------------------|
| **CodeGemma-7B** | 32.1% | **0.01x** (本地免费) | **极高** |
| deepseek-v4-flash | 32.6% | 1x | 基准 |
| GPT-4o | 50.8% | ~30x | 中等 |

---

## 九、结论与建议

### 9.1 核心结论

1. **小模型也能打**: CodeGemma-7B 以 7B 参数取得 32.11%，证明小模型在代码生成上并非无竞争力
2. **错误性质不同**: CM-7B 偏向"能做但不精确"（高 AssertionError），Flash 偏向"做不出来"（高 TypeError）
3. **领域互补**: CM-7B 在基础 Python 更强，Flash 在数据科学/数据库更强
4. **本地部署潜力**: 7B 模型可在本地运行，适合隐私敏感或离线场景

### 9.2 改进建议

| 优先级 | 措施 | 预期收益 | 说明 |
|--------|------|----------|------|
| ⭐⭐⭐ | **Multi-sampling** | Pass@5 → 45%+ | 多采样可弥补逻辑不精确问题 |
| ⭐⭐ | **Few-shot with correct API** | 提升 3-5% | 修正 sklearn/datetime 的API混淆 |
| ⭐⭐ | **Prompt 中加入边界处理提示** | 减少异常缺失 | 显式要求处理 ValueError/FileNotFoundError |
| ⭐ | 与 Flash 组合使用 | 取各自优势 | 基础Python用CM-7B，数据科学用Flash |

---

*报告由 convsimple 自动生成*  
*实验环境: Windows 11, Python 3.13, BigCodeBench v0.1.0*  
*生成参数: model=google/codegemma-7b-it, temperature=0, backend=vllm*
