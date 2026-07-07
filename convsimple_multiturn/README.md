# 多轮代码生成对比评测流水线

这是一个基于 `convsimple2` 构建的**多轮代码生成自动化评测框架**。该框架旨在评估大语言模型（LLM）在面对代码执行失败时，利用不同上下文提示策略（Prompting Strategies）进行自我修复（Self-debugging/Self-correction）的能力。

## 🌟 核心功能与评测指标

框架支持多轮对话循环（默认最大 10 轮），并在所有策略运行结束后自动计算以下指标以生成对比报告：
- **Pass@1**: 首轮（Turn 0）直接解决问题的比例。
- **Recall**: 在最大轮数限制内（如 10 轮）最终成功解决问题的比例。
- **MRR (Mean Reciprocal Rank)**: 平均倒数排名。如果模型在第 $k$ 轮解决问题，得分为 $1/(k+1)$；如果在规定轮数内未解决，得分为 $0.0$。该指标用于衡量模型解决问题的速度与效率。

## 🔍 支持的对比策略

对于每个测试任务，框架将独立运行以下策略进行评测与对比：

1. **策略 A: Baseline (Full History Append)**
   - **机制**：传统的全量上下文拼接。将历史所有轮次（Turn $0$ 到 $t-1$）的失败代码和完整报错（Traceback）以注释形式追加到 Prompt 中。

2. **策略 B: Code Only (No Error History)**
   - **机制**：剥离报错信息的对照组。只提供上一轮最新生成的代码，并提示模型“代码测试失败，请重试”，但**不提供任何报错堆栈信息**。

3. **策略 C: Dynamic Trajectory Pruning (动态轨迹剪枝)**
   - **机制**：只保留原始问题描述、**最新一轮**的代码和**最新一轮**的报错，丢弃早期无效的中间状态。
   - **干预机制**：计算最新报错与上一轮报错的文本相似度（Jaccard 相似度）。如果错误完全一致或高度相似（>0.8），则向模型动态注入强烈系统警告。

4. **策略 D: Baseline with Hint**
   - **机制**：在 Baseline 基础上增加防重复的静态提示。

5. **策略 E: Two Turn Window**
   - **机制**：仅保留最近两轮的失败记录，作为上下文窗口。

6. **策略 F: Structured Diagnosis (结构化错误分类 + 精准定位诊断)**
   - **机制**：强制解析 Traceback，生成 Error Type、Faulty Line 和 Localized Suggestion，并作为结构化字段注入 Prompt，以降低模型的认知负担。

7. **策略 G: Adaptive Subgoal (自适应轮次重置 + 强制子目标分解)**
   - **机制**：当 Turn >= 3 且错误高度相似时，触发上下文硬重置，并注入强制子目标指令（如“重写核心函数”、“使用不同数据结构”），打破局部最优。

8. **策略 H: Forced Chain-of-Thought (强制最小推理链)**
   - **机制**：在提示中增加预填充推理模板，强制模型在输出代码前填写 Expected behavior、Actual output、Root cause 和 Fix plan。

9. **策略 I: Smart Adaptive Diagnoser (智能自适应诊断器)**
   - **机制**：结合策略 F 和 G。在 Turn 1-2 使用结构化诊断；当 Turn >= 3 且错误重复时，触发自适应子目标与硬重置，大幅提升多轮自我修复的成功率。

10. **策略 J-Pro: Cognitive-State Driven Hierarchical Debugger (认知状态驱动的层级调试器)**
    - **机制**：一个包含五大协同模块的微型调试操作系统。
      - **Context & State Manager**: 提取错误指纹，监控认知死循环。
      - **AST Block Analyzer**: 轻量级语法树切片，自动将代码分为数据准备、核心算法、格式化输出三个逻辑块并定位故障块。
      - **Strategy Router**: 根据认知状态动态路由：
        - *探索期*：强制模型仅对出问题的 Block 进行逐步干运行与 Hierarchical CoT 推理。
        - *僵局期*：连续在同一行犯错时，提示模型先前的心理模拟错误，并要求其结合沙箱真实 Traceback 变量快照进行混合对比调试。
        - *破局期*：判定陷入认知死循环时，强制丢弃历史逻辑并注入彻底改变数据结构或算法的子目标。

## 📁 文件结构

- `run_compare.py`: 主入口 (Orchestrator)。负责调度三种策略的独立运行，拦截和动态修改原始测试用例的 Prompt，解析沙箱结果更新任务状态，并输出最终的 Markdown 格式对比报告。
- `context_manager.py`: 策略管理器。实现 `build_next_prompt` 函数，根据不同的策略动态构建每一轮的 Prompt 上下文。
- `eval_utils.py`: 状态管理与评测工具。包含 `TaskState` 数据结构以及 `MRR`, `Pass@1`, `Recall` 的计算逻辑。
- `output/` (自动生成): 存放评测过程中产生的各种生成的 `.jsonl` 代码、消毒后的代码以及沙箱评测结果。文件名前缀严格区分策略与轮数（如 `baseline_turn0...`），确保状态完全隔离。

### 关于 CS1 数据集

除了默认的 BigCodeBench，本框架也支持本地自定义的 **CS1 数据集**。
该数据集总计包含 **165** 道题目，由 `questionCS1` (题目描述) 和 `testcasesCS1` (I/O测试用例) 两个文件夹组成。由于支持自动重定向标准输入输出并将其转换为沙箱测试脚本，你可以使用 `--dataset cs1` 参数轻松在这些题目上运行多轮自我修复评测。

## 🚀 快速开始

请确保 `convsimple_multiturn` 与 `convsimple2` 处于同级目录，因为本项目依赖并复用了 `convsimple2` 中的 `generate`、`sanitize` 和 `evaluate` 核心组件。

### 常用运行参数

- `--dataset NAME`: 选择底层评测使用的数据集。默认为 `bigcodebench`，也可选 `cs1`（对应本地自定义的 `questionCS1` 与 `testcasesCS1` 数据集）。
- `--limit N`: 限制测试题目的数量，用于低成本的本地调试与快速验证（例如 `--limit 3`）。
- `--max_turns N`: 设置每个任务最大重试的轮数（默认为 10）。
- `--backend NAME`: LLM 后端类型，支持 `openai`（默认）与 `ollama`（本地部署）。
- `--model NAME`: 评测的模型名称。OpenAI 后端默认为 `gpt-4o-mini`，Ollama 后端需填写已 pull 的模型名（如 `qwen2.5-coder:7b`）。
- `--api_key KEY`: OpenAI 格式的 API Key（Ollama 后端不需要）。
- `--base_url URL`: API 地址。OpenAI 后端为 API 中转站地址，Ollama 后端为本地服务地址（默认 `http://localhost:11434`）。
- `--output_dir DIR`: 运行中间文件的输出目录（默认为 `output`）。

### 运行示例

执行一个小规模测试，只跑前 3 道题，最大轮数为 2 轮：

```bash
python run_compare.py --limit 3 --max_turns 2 --model "gpt-4o-mini"
```

使用自定义的 CS1 数据集进行测试：

```bash
python run_compare.py --dataset cs1 --limit 3 --max_turns 2 --model "gpt-4o-mini"
```

使用第三方中转站 API（ikuncode）：

```bash
python run_compare.py --dataset cs1 --model "gpt-5.4" --api_key "sk-Y5L4AiVghljL42zkLzAUrkVDoPS0MLXiE2AIvPwVuOZKWOgO" --base_url "https://api.ikuncode.cc"
```

使用本地 Ollama 部署的模型（需先 `ollama pull <model>`）：

```bash
# 确保 Ollama 已启动，然后用 --backend ollama 即可
python run_compare.py --dataset cs1 --backend ollama --model "qwen2.5-coder:7b" --limit 3 --max_turns 2

# 如果 Ollama 运行在非默认端口
python run_compare.py --dataset cs1 --backend ollama --model "qwen2.5-coder:7b" --base_url "http://localhost:11434" --limit 3 --max_turns 2
```

运行结束后，控制台将打印出漂亮的 Markdown 格式成绩对比表格：

```markdown
# Evaluation Results

| Strategy | Pass@1 | Recall | MRR |
|---|---|---|---|
| baseline | ...% | ...% | ... |
| code_only | ...% | ...% | ... |
| dynamic_pruning | ...% | ...% | ... |
```

## ⚠️ 注意事项
如果运行中出现底层依赖库（如 `numpy`, `pandas`, `tree_sitter`）引发的错误，请先确保 `convsimple2/bigcodebench` 相关的运行环境已经正确配置且无包版本冲突。

使用 Ollama 后端前，请确保：
1. Ollama 已安装并正在运行（`ollama serve`）
2. 已 pull 目标模型（`ollama pull <model>`）
3. 已安装 Python ollama 包（`pip install ollama`）
