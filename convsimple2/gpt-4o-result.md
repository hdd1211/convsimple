# GPT-4o BigCodeBench 实验结果报告

## 实验概览

| 参数 | 值 |
|------|-----|
| 模型 | gpt-4o |
| 数据集 | BigCodeBench (instruct subset, 1140 tasks) |
| 通过 | 579 |
| 失败 | 554 |
| 超时 | 7 |
| **Pass@1** | **50.79%** |
| 解码策略 | Greedy (temperature=0) |
| Max Output Tokens | 4096 |
| Python 版本 | 3.13 |
| 操作系统 | Windows 11 |
| 后端 | OpenAI-compatible API |

---

## 一、与 deepseek-v4-flash 对比总览

| 指标 | deepseek-v4-flash | gpt-4o | 差异 |
|------|-------------------|--------|------|
| Pass@1 | 32.63% | **50.79%** | +18.16pp |
| 通过数 | 372/1140 | **579/1140** | +207 |
| 超时数 | 20 | **7** | -13 |
| 主要错误类型 | TypeError (32.7%) | **AssertionError (31.1%)** | 错误类型转变 |

> 💡 **核心差异**: GPT-4o 的 Pass@1 比 deepseek-v4-flash 提升了 **18.2 个百分点**（相对提升 55.6%）。
> 最显著的变化：TypeError 从 373 → 49（**减少 87%**），表明 GPT-4o 几乎不会返回 None/类型错误，
> 而 deepseek-v4-flash 大量返回 None 导致解包失败。

---

## 二、错误类型分布

| 错误类型 | 数量 | 占比 | 说明 |
|---------|------|------|------|
| AssertionError | 354 | 31.1% | 测试断言失败 — 输出值与预期不完全匹配 |
| ValueError | 67 | 5.9% | 参数值不合法、数据格式错误 |
| TypeError | 49 | 4.3% | 类型错误（参数类型、None返回等） |
| AttributeError | 20 | 1.8% | 对象缺少方法/属性 |
| KeyError | 20 | 1.8% | 字典键/DataFrame 列名错误 |
| Other | 18 | 1.6% | 其他未分类错误 |
| FileNotFoundError | 11 | 1.0% | 测试依赖的文件路径不存在 |
| Timeout | 7 | 0.6% | 代码执行超时 |
| IndexError | 6 | 0.5% | 列表/数组索引越界 |
| PermissionError | 3 | 0.3% | 临时文件清理权限（Windows） |
| OSError | 3 | 0.3% | 操作系统级错误 |
| ModuleNotFound | 2 | 0.2% | 缺少模块 |
| SyntaxError | 1 | 0.1% | 语法错误 |

```
GPT-4o 错误分布（占比）
████████████████████████████████████ AssertionError 31.1%
███████ ValueError 5.9%
█████ TypeError 4.3%
██ AttributeError 1.8%
██ KeyError 1.8%
█ Other 1.6%
█ FileNotFoundError 1.0%

vs. deepseek-v4-flash
████████████████████████████████████ TypeError 32.7%  ← GPT-4o 几乎消除了此项
██████████████████████████ AssertionError 22.8%
████ ValueError 3.5%
```

---

## 三、Task ID 区间分析

| 区间 | ID 范围 | 题目数 | 通过 | 通过率 | vs Flash | 主要领域 |
|------|---------|--------|------|--------|----------|----------|
| 基础数据结构 | 0-59 | 60 | 36 | **60.0%** | +33.3pp | 基本 Python 数据结构 |
| 核心算法 | 60-149 | 90 | 39 | **43.3%** | +16.6pp | itertools/random/collections |
| 文件与数据处理 | 150-299 | 150 | 67 | **44.7%** | +22.0pp | JSON/CSV/文件 I/O |
| Web & API | 300-449 | 150 | 76 | **50.7%** | +20.0pp | Flask/Django/requests |
| 数据库与系统 | 450-599 | 150 | 78 | **52.0%** | +18.0pp | SQL/文件系统/配置 |
| Shell 与子进程 | 600-799 | 200 | 117 | **58.5%** | +19.0pp | subprocess/os/psutil |
| 数据科学 | 800-999 | 200 | 101 | **50.5%** | +9.0pp | pandas/numpy/scikit-learn |
| 可视化与进阶 | 1000-1139 | 140 | 65 | **46.4%** | +18.5pp | matplotlib/seaborn |

### 可视化图表

```
70% ┤
    ┤
60% ┤  ██                                  ██         GPT-4o
    ┤  ██                                  ██  ██
50% ┤  ██       ██  ██  ██  ██  ██         ██  ██
    ┤  ██       ██  ██  ██  ██  ██         ██  ██
40% ┤  ██  ██   ██  ██  ██  ██  ██         ██  ██
    ┤  ██  ██   ██  ██  ██  ██  ██         ██  ██
30% ┤  ██  ██   ██  ██  ██  ██  ██   ...   ██  ██
    ┤  ██  ██   ██  ██  ██  ██  ██   ...   ██  ██
20% ┤  ██  ██   ██  ██  ██  ██  ██   ...   ██  ██
    └─────────────────────────────────────────────────
      基础  算法  文件IO  Web   DB   Shell DataSci 可视化
      
      ██ = GPT-4o (50.79% avg)
      深色背景 = deepseek-v4-flash (32.63% avg)
```

> 💡 GPT-4o 在所有领域均全面超越 deepseek-v4-flash。**基础数据结构**提升最为显著（+33.3pp），该领域 deepseek-v4-flash 频繁返回 None 导致大量 TypeError，而 GPT-4o 基本解决了这一问题。

---

## 四、错误类型深度对比

### 4.1 TypeError 对比

| 模型 | TypeError 数 | 占比 | 说明 |
|------|-------------|------|------|
| deepseek-v4-flash | 373 | 32.7% | 最大的失败原因 |
| **GPT-4o** | **49** | **4.3%** | 减少了 **87%** |

GPT-4o 的 TypeError 大幅减少说明：
- ✅ 函数基本不会返回 None/空值
- ✅ 参数类型使用正确
- ✅ 异常处理更完善，不会因类型错误导致函数崩溃

### 4.2 AssertionError 对比

| 模型 | AssertionError 数 | 占比 | 说明 |
|------|-------------------|------|------|
| deepseek-v4-flash | 260 | 22.8% | 第二位失败原因 |
| **GPT-4o** | **354** | **31.1%** | **第一位失败原因** |

AssertionError 数量反而更多了，但这实际上是**好现象**——说明 GPT-4o 的代码已经能正常执行，只是在 `assertEqual(value, expected)` 这种精确值匹配上仍有差距，而非之前的代码直接崩溃。

### 4.3 错误性质转变

```
deepseek-v4-flash:  代码崩溃 (TypeError) > 逻辑错误 (Assertion) > 其他
                        ↓ 模型升级
GPT-4o:             逻辑错误 (Assertion) > 边界处理 (ValueError) > 其他
```

**模型升级后错误从"代码跑不起来"转变为"代码跑起来了但结果不完全对"**，这是典型的能力跃迁模式。

---

## 五、典型失败案例分析

### 5.1 GPT-4o 新增的通过案例（vs Flash）

| Task ID | 任务描述 | Flash | GPT-4o |
|---------|---------|-------|--------|
| BigCodeBench/0 | 排列绝对差均值计算 | ❌ TypeError | ✅ Pass |
| BigCodeBench/2 | 随机字母字典创建 | ❌ TypeError | ✅ Pass |
| BigCodeBench/5 | 字母列表标准差计算 | ❌ TypeError | ✅ Pass |
| BigCodeBench/6 | 正则匹配日志文件 | ❌ TypeError | ✅ Pass |
| BigCodeBench/8 | 整数转Counter | ❌ TypeError | ✅ Pass |

> 以上任务在 deepseek-v4-flash 全部因 TypeError（返回 None）失败，GPT-4o 全部通过。

### 5.2 GPT-4o 仍然失败的案例

| Task ID | 错误类型 | 任务描述 | 原因 |
|---------|---------|---------|------|
| BigCodeBench/3 | AssertionError | 字母到随机数均值的字典 | 输出精度/格式偏差 |
| BigCodeBench/7 | AssertionError | CSV最佳销售产品查找 | ValueError 未正确抛出 |
| BigCodeBench/12 | FileNotFoundError | 执行 Shell 脚本并记录日志 | 测试环境文件路径不存在 |
| BigCodeBench/20 | ModuleNotFound | seaborn 做 pairplot | 评估环境缺少 seaborn |

---

## 六、模型能力评估

### 6.1 GPT-4o 擅长领域

| 领域 | 通过率 | 领先 Flash |
|------|--------|-----------|
| **基础数据结构** (0-59) | **60.0%** | +33.3pp |
| **Shell 与子进程** (600-799) | **58.5%** | +19.0pp |
| **数据库与系统** (450-599) | **52.0%** | +18.0pp |
| **Web & API** (300-449) | **50.7%** | +20.0pp |

### 6.2 GPT-4o 相对薄弱领域

| 领域 | 通过率 | 仍领先 Flash |
|------|--------|-------------|
| 核心算法 (60-149) | 43.3% | +16.6pp |
| 文件与数据处理 (150-299) | 44.7% | +22.0pp |
| 可视化与进阶 (1000-1139) | 46.4% | +18.5pp |

> ⚠️ 注意 GPT-4o 的"薄弱"是相对的——最低通过率 43.3% 仍高于 deepseek-v4-flash 的最高通过率 41.5%。

### 6.3 GPT-4o 核心优势

1. **代码完整性**: 不会遗漏函数体、不会返回 None，代码总是"完整"的
2. **类型安全意识**: 参数类型、返回值类型认识准确，`isinstance` 检查使用得当
3. **异常处理**: 能正确实现 `try/except/raise` 模式
4. **API 掌握**: 对 pandas/matplotlib/flask 等库的 API 调用准确度远高于 Flash
5. **多步骤流程**: 能正确处理文件读写、网络请求、数据转换等多步骤任务

### 6.4 GPT-4o 遗留缺陷

1. **精确值匹配**: 随机数种子、浮点精度等导致输出与预期不完全一致
2. **边界条件**: 空输入、None输入、极端值等边缘情况仍有遗漏
3. **字符串精确匹配**: `assertEqual` 中的字符串细微差异（如末尾空格、换行符）
4. **DataFrame/Series 格式**: index name、dtype、column order 等细节差异

---

## 七、与其他模型对比参考

| 模型 | BigCodeBench Pass@1 | 说明 |
|------|---------------------|------|
| deepseek-v4-flash | 32.6% | 轻量级模型 |
| deepseek-v4-pro | 待测 | DeepSeek 中端模型 |
| **GPT-4o** | **50.8%** | OpenAI 旗舰模型 |
| Claude 3.5 Sonnet (参考) | ~50-60% | Anthropic 强编码模型 |
| GPT-4 Turbo (参考) | ~50-60% | OpenAI 上代旗舰 |

---

## 八、两模型对比总结

### 错误性质分布对比

| 错误类型 | deepseek-v4-flash | GPT-4o | 改善幅度 |
|---------|-------------------|--------|---------|
| TypeError | 373 (32.7%) | 49 (4.3%) | **↓ 86.9%** |
| AssertionError | 260 (22.8%) | 354 (31.1%) | ↑ 36.2% |
| ValueError | 40 (3.5%) | 67 (5.9%) | ↑ 67.5% |
| ModuleNotFound | 5 (0.4%) | 2 (0.2%) | ↓ 60.0% |
| Timeout | 20 (1.8%) | 7 (0.6%) | ↓ 65.0% |
| **总失败** | **748 (65.6%)** | **554 (48.6%)** | **↓ 25.9%** |

### 各领域通过率对比

```
               Flash    GPT-4o   提升
基础数据结构   26.7% → 60.0%  +33.3pp  ← 提升最大
核心算法      26.7% → 43.3%  +16.6pp
文件IO       22.7% → 44.7%  +22.0pp
Web & API    30.7% → 50.7%  +20.0pp
数据库       34.0% → 52.0%  +18.0pp
Shell        39.5% → 58.5%  +19.0pp
数据科学     41.5% → 50.5%  +9.0pp   ← 提升最小
可视化       27.9% → 46.4%  +18.5pp
```

> 数据科学领域（pandas/numpy）提升最小（+9pp），因为 Flash 在该领域已经是其最强领域。
> 基础数据结构提升最大（+33.3pp），因为 Flash 在此领域有最多的 TypeError（返回 None）。

---

## 九、结论与建议

### 9.1 核心结论

1. **GPT-4o Pass@1 = 50.79%，显著优于 deepseek-v4-flash (32.63%)**
2. **最大改进**: 消灭了 TypeError（-87%），代码不再因返回 None 而崩溃
3. **剩余瓶颈**: AssertionError 成为主要错误（31.1%），属于输出精确度问题而非代码质量
4. **全领域领先**: GPT-4o 在所有 8 个区间全面超越 Flash，最低区间也有 43.3%

### 9.2 改进建议

| 优先级 | 措施 | 预期收益 | 说明 |
|--------|------|----------|------|
| ⭐⭐⭐ | **多采样 + 投票** | Pass@5 → 60%+ | temperature=0.8, n_samples=5 |
| ⭐⭐ | 增大 max_tokens→8192 | 减少截断 | 当前仍有少数代码很长的 case |
| ⭐ | 安装 seaborn/nltk 等依赖 | +~1% | 少量 ModuleNotFound 可消除 |
| ⭐ | Few-shot 边界处理 | 提升 2-3% | 强化空输入/None 等边界场景 |

---

*报告由 convsimple 自动生成*  
*实验环境: Windows 11, Python 3.13, BigCodeBench v0.1.0*  
*生成参数: model=gpt-4o, temperature=0, max_tokens=4096, backend=openai*
