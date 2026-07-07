# ConvSimple

ConvCodeWorld 的 Windows 精简迁移版，仅保留 `run_initial_code_generation.sh` 的 OpenAI 后端流水线。已配置第三方 API 中转站 `api.ofox.ai`。

## 流水线

```
BigCodeBench 数据集 → OpenAI API 生成代码 → Sanitize + Calibrate → 沙箱测试评估 → 输出结果
```

三步流水线，与原始 `run_initial_code_generation.sh` 行为完全一致：

1. **generate** — 通过 OpenAI API 为 BigCodeBench 每个任务生成代码
2. **sanitize** — 用 tree-sitter 提取有效代码 + 校准（calibrate）
3. **evaluate** — 用 `unittest` 沙箱执行测试（`--no-gt --decision n`）

## 快速开始

### 1. 安装核心依赖

```powershell
cd convsimple
pip install -r requirements.txt
```

### 2. 安装评估依赖（推荐用国内镜像）

BigCodeBench 各任务生成的代码会 import 大量第三方 Python 库，缺少会导致 pass@1 极低。**评估前必须安装**：

```powershell
# 使用清华镜像，速度快很多
pip install -r requirements-eval.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

其他可用镜像源：`https://mirrors.aliyun.com/pypi/simple/`、`https://pypi.mirrors.ustc.edu.cn/simple/`

依赖分两级：

| 文件 | 大小 | 覆盖率 |
|------|------|--------|
| `requirements-eval.txt` | ~60 个库，安装快 | 覆盖 85%+ 任务 |
| `requirements-eval-heavy.txt` | 体积大的库 | 覆盖剩余任务（图像/音频/GIS/ML） |

```powershell
# 核心依赖（安装快，覆盖绝大多数任务）
pip install -r requirements-eval.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 大型依赖按需安装（scipy、opencv、librosa、geopandas 等，可先跳过）
pip install -r requirements-eval-heavy.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

> `tensorflow` / `keras` 在 Python 3.13 无法安装，相关任务涉及不到 5 题，可忽略。

### 3. 运行

```powershell
python run.py deepseek-v4-flash
```

如需更换 API Key：

```powershell
python run.py deepseek-v4-flash --api_key "sk-your-key" --base_url "https://your-proxy.com/v1"
```

## 使用说明

```powershell
python run.py <MODEL_NAME> [--api_key KEY] [--base_url URL] [--temperature T] [--n_samples N] [--subset S] [--output_dir D] [--dataset DS]
```

| 参数 | 说明 | 默认值 |
|---|---|---|
| `MODEL_NAME` | 模型名（如 `deepseek-v4-flash`） | 必填 |
| `--api_key` | API Key | `sk-1a8c...`（已内置） |
| `--base_url` | API 地址 | `https://api.deepseek.com` |
| `--temperature` | 采样温度 | `0`（贪婪解码） |
| `--n_samples` | 每个任务生成样本数 | `1` |
| `--subset` | BigCodeBench 子集 | `instruct` |
| `--output_dir` | 结果输出目录 | `sanitized_calibrated_samples` |
| `--dataset` | 使用的数据集 | `bigcodebench` (可选: `cs1`) |

### 关于 CS1 数据集

CS1 数据集是本地自定义的编程测试数据集，包含 **165** 道题目。
每道题目对应 `questionCS1` 文件夹中的 JSON 描述文件，以及 `testcasesCS1` 文件夹中的多组输入输出测试用例。在运行流水线时，如果指定 `--dataset cs1`，框架会自动将这些用例组装成符合 `unittest` 格式的沙箱测试代码进行评估。

### 示例

```powershell
# DeepSeek 模型
python run.py deepseek-v4-flash

# 使用自定义 CS1 数据集
python run.py gpt-4o-mini --dataset cs1

# 指定其他中转站
python run.py openai/gpt-4o --base_url "https://another-proxy.com/v1"

# 非贪婪采样
python run.py deepseek-v4-flash --temperature 0.8 --n_samples 5
```

## 输出

运行完毕后，`sanitized_calibrated_samples/instruct/` 下会生成：

- `<model>--bigcodebench-instruct--openai-0-1-sanitized-calibrated.jsonl` — 清理校准后的代码
- `<model>--bigcodebench-instruct--openai-0-1-sanitized-calibrated_eval_results.json` — 评估结果

## 中转站配置

代码中已显式配置中转站：

```python
# run.py 中的默认值
client = OpenAI(
    api_key="sk-...",
    base_url="https://api.deepseek.com",
)
```

模型名需使用中转站要求的格式，如 `deepseek-v4-flash`。

## 与原项目的关系

本目录是 [ConvCodeWorld](https://github.com/hanhojae/ConvCodeWorld) 中 `run_initial_code_generation.sh` 的 Windows 迁移版：

- 仅支持 **OpenAI** 后端（vllm / azure_openai 已移除）
- 已适配第三方 API 中转站
- 已修复 Unix 专属系统调用（`signal.alarm`、`signal.setitimer`、`os.getpgid`、`os.setsid` 等）
- 支持断点续传（自动跳过已完成的任务，仅重跑 solution 为空的行）
- 无需 Conda 环境，直接 `pip install` 即可
- `run.py` 等价于原项目的 `bash run_initial_code_generation.sh <MODEL> openai`

## 文件说明

| 文件 | 用途 |
|------|------|
| `requirements.txt` | 核心依赖（代码生成、清理、评估框架） |
| `requirements-eval.txt` | 评估阶段依赖（BigCodeBench 各任务用到的第三方库） |
| `run.py` | 主入口，一键运行完整流水线 |
| `bigcodebench/` | BigCodeBench 库（generate / sanitize / evaluate） |
| `setup.py` / `setup.cfg` | 包安装配置（可选 `pip install -e .`） |
| `sanitized_calibrated_samples/` | 结果输出目录 |
