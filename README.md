# python-project

一个使用 uv 管理依赖、通过本机 Ollama 调用 Qwen 判断钓鱼邮件的 Python 项目。

## 安装 uv

Windows PowerShell：

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

macOS / Linux：

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

安装后重新打开终端，并运行 `uv --version` 检查。

官方文档：[安装 uv](https://docs.astral.sh/uv/getting-started/installation/)。

## 快速开始

Qwen 和 TF-IDF 基线默认分析仓库中的 `data/raw/train100.csv`（完整训练集的前 100 条记录，原名 `train2.csv`）。若先用 Qwen 试跑 10 条，可用 `--input data/raw/train1.csv --output outputs/train1_results.json`。

```bash
git clone https://github.com/LeoCa2026/python-project.git
cd python-project
uv sync --locked
uv run --locked python -m python_project
```

运行前保持 Ollama 运行，并安装 `qwen3:4b-instruct-2507-q4_K_M`。程序默认使用这个模型，读取 `data/raw/train100.csv`，逐条显示识别进度，将结果保存到 `outputs/train100_qwen4b_results.json` 并生成同名 Markdown 报告。之前的 1.7B 结果使用独立的 `train100_results` 文件名。

也可以按模块运行：

```bash
uv run --locked python -m python_project
```

项目默认使用 Python 3.11.17，由 `.python-version` 指定；缺少合适的 Python 时，uv 会自动下载。
`uv sync` 会创建 `.venv` 并安装项目，无需手动激活虚拟环境。

## 管理依赖

添加运行依赖（示例）：

```bash
uv add requests
```

添加开发依赖（示例）：

```bash
uv add --dev pytest
```

移除依赖：

```bash
uv remove requests
```

更新指定依赖：

```bash
uv lock --upgrade-package requests
uv sync --locked
```

添加或更新依赖后，将 `pyproject.toml` 和 `uv.lock` 一起提交。
`uv.lock` 由 uv 自动生成和维护，请勿手动编辑；`.venv` 不提交到 Git。

## 构建项目

```bash
uv build
```

构建文件输出到 `dist/`。

## 项目结构

```text
python-project/
├── data/
│   └── raw/
│       ├── .gitkeep
│       ├── README.txt
│       ├── train1.csv
│       ├── train100.csv
│       ├── validation.csv
│       └── test.csv
├── src/
│   └── python_project/
│       ├── __init__.py
│       ├── baseline.py
│       ├── baseline_model.py
│       ├── dataset.py
│       ├── detector.py
│       └── __main__.py
├── .gitignore
├── .python-version
├── pyproject.toml
├── uv.lock
└── README.md
```

在 `src/python_project/` 中添加项目代码，使用 `uv add` 管理依赖。
详细说明见 [uv 项目指南](https://docs.astral.sh/uv/guides/projects/)。

## 数据集

数据放在项目根目录下的 `data/raw/`。仓库已包含：

- `train1.csv`（前 10 条训练集记录）
- `train100.csv`（前 100 条训练集记录，Qwen 和基线的默认评估输入）
- `validation.csv`
- `test.csv`
- `README.txt`（数据集说明）

完整的 `train.csv` 和额外的 `train1000.csv` 仅保留在本地，并已加入 `.gitignore`。基线训练需要 `train.csv`；在另一台电脑运行基线前，请把它单独复制到 `data/raw/`。Qwen 和 TF-IDF 基线默认在同一份 `train100.csv` 上试跑。

`.gitkeep` 用于让 Git 保留目录，不影响数据读取。
保留原始数据；后续处理后的数据可另存到 `data/processed/`。

## 本地邮件识别试跑

`detector.py` 只把 `email_text` 发给本机模型；`label` 只用于核对结果。模型输出判断（0=正常，1=钓鱼）、英文理由和原文引用。JSON 字段名、保存的系统提示词以及 Markdown 报告的标题、字段说明和状态文字使用英文。邮件主题和证据引用保留原文语言，不进行翻译。程序检查引用是否逐字出现在输入邮件中，这项检查不代表证据一定能支持判断。

此设置只影响之后生成的结果，之前的中文报告不会自动转换。需要保留旧结果时，可以指定新的输出路径：

```powershell
uv run --locked python-project --output outputs/train100_qwen4b_rerun.json
```

完成后会同时生成 `outputs/train100_qwen4b_rerun.md` 英文报告。

默认运行：

```powershell
uv run --locked python-project
```

也可以指定输入、输出和模型，例如先用 10 条数据检查流程：

```powershell
uv run --locked python-project --input data/raw/train1.csv --output outputs/train1_results.json --model qwen3:1.7b
```

结果每处理完一条就保存一次。请求或解析失败会明确记录为错误，不能当作正常邮件。默认的 100 条数据用于试跑，不代表正式测试效果。

## TF-IDF＋逻辑回归基线（RQ1）

该命令在本机 CPU 上运行，无需 Ollama。仓库已包含 `train100.csv`，
先把完整版 `train.csv` 单独复制到 `data/raw/`，然后从项目根目录执行：

```powershell
uv run --locked python -m python_project.baseline
```

默认和 Qwen 一样，在 `train100.csv` 的 100 封邮件上评估。训练时从
`train.csv` 排除与这批邮件文本完全相同的记录；即使通过 `--limit` 少跑几封，
仍会保留整份样本不参与训练。这个检查只排除文本完全相同的邮件，不检查相似模板，
所以结果仅用于试跑。
可用 `--limit` 指定评估数量，`--limit 0` 表示评估整个输入文件。TF-IDF 只从训练集
学习词汇和权重；逻辑回归用训练标签学习分类，按类别频率加权。预测时只使用
`email_text`，评估标签仅用于评分。JSON 记录逐条预测、模型参数和耗时，
Markdown 提供英文汇总，包括混淆矩阵、钓鱼精确率、召回率、F1、误报率和处理成功率。

如需在验证集评估前 1,000 封，可加 `--input data/raw/validation.csv --limit 1000`。选择独立的
验证集或测试集时，基线用完整的 `train.csv` 训练。确定配置后再评估保留的测试集：

```powershell
uv run --locked python -m python_project.baseline --input data/raw/test.csv --limit 0
```

默认试跑和全量测试的结果文件分别命名为 `outputs/baseline_train100_first100_results.json` 和
`outputs/baseline_test_results.json`，并生成对应的 `.md`。重新运行会覆盖
对应文件；如需另外保存，可用 `--output` 指定新文件名。正式对比时，
让 Qwen 也读取同一份 `test.csv`，报告双方的处理成功率，并注明分类指标
的统计范围。两个方法的结果都受数据源与标签相关性的限制。

## 已保存的对照实验

仓库的 `outputs/summaries/experiment_summary.json` 和同名英文 Markdown 报告
只保存统计结果，不包含邮件主题、原文引用或模型生成的理由。汇总涵盖
TF-IDF＋逻辑回归、Qwen 1.7B、Qwen 4B Instruct、Qwen 8B、Llama 3.2 3B、
Phi-4 Mini 和 Gemma 3 4B 的 100 封对照，以及 Llama 的 10 封试跑。
基线逐条预测和汇总也已保存在 `outputs/baseline_train100_first100_results.json`
及对应 Markdown 文件中。
这些是训练集样本上的开发实验，不是独立测试集上的最终性能。
这些早期开发实验的大模型原始报告仍保留在本地，默认不提交到 GitHub。
已有报告不会因代码或默认设置改变而自动更新，重新运行时请用单独的
`--output` 文件名保留旧结果。

## 在安装 4B Instruct 模型的新电脑上运行

确认本机已有 `data/raw/train100.csv`，并保持本机 Ollama 运行。进入包含 `pyproject.toml` 的项目目录后执行：

```powershell
uv sync --locked
uv run --locked python -m python_project
```

程序通过 `http://localhost:11434` 连接当前电脑上的 Ollama。`--model` 可以覆盖默认的 4B Instruct；指定其他模型时，建议同时用 `--output` 指定单独的结果文件。

当前请求等待超时仍为 180 秒，上下文容量仍为 4096 token；较长邮件可能超过容量限制。单条请求失败会记录错误并继续处理下一条。程序再次运行会从第一条开始，覆盖指定位置的旧结果；如需保留旧结果，可用 `--output` 指定新的文件名。

## 最终测试集统计图

`scripts/` 中的六个 matplotlib 脚本用于绘制最终报告的统计图。
图表基于新电脑上六种方法对同一份 `test.csv` 的运行结果，测试集包含
3,365 封邮件（250 封钓鱼邮件、3,115 封正常邮件）。

| Figure | 内容 | 图片 |
| --- | --- | --- |
| 1 | 六种方法的钓鱼 F1 | [Figure 1](outputs/figures/figure1_phishing_f1.png) |
| 2 | 六种方法的 Precision 与 Recall | [Figure 2](outputs/figures/figure2_precision_recall.png) |
| 3 | 六种方法的误报率 | [Figure 3](outputs/figures/figure3_false_positive_rate.png) |
| 4 | 六种方法的处理覆盖率 | [Figure 4](outputs/figures/figure4_processing_coverage.png) |
| 5 | 五个 LLM 的引用级匹配率 | [Figure 5](outputs/figures/figure5_quote_matching.png) |
| 6 | 五个 LLM 的邮件级匹配率 | [Figure 6](outputs/figures/figure6_email_matching.png) |

每张图均提供 300 dpi PNG、矢量 PDF、英文图注和统计 CSV，保存在
`outputs/figures/`。CSV 只包含汇总指标、计数和源文件校验值，不包含邮件内容。
这些最终测试集图表与 `outputs/summaries/` 中较早的训练样本开发实验分别保存。

TF-IDF 基线的完整测试结果已保存到仓库的
`outputs/baseline_test_results.json` 和 `outputs/baseline_test_results.md`，
包括逐封预测、汇总指标和模型配置，不包含邮件主题、原文引用或模型理由。
五个 LLM 的原始测试结果 JSON 和 Markdown 报告仍保留在本地 `outputs/`；
这些报告包含邮件主题、引用及模型理由。重新生成全部对比图前，需要将这
五份 LLM JSON 复制到本机 `outputs/`，具体文件名及运行命令见
[绘图说明](scripts/README.md)。例如，在项目根目录运行：

```powershell
uv run --locked --group plotting python scripts/plot_figure1_f1.py --results-dir outputs
```

`plotting` 依赖组包含 matplotlib。绘图只读取保存的结果，不会再次运行大模型
或训练基线。Figures 1–3 的分类指标排除处理失败的邮件；Figure 4 使用全部
尝试处理的邮件。Figure 5 按引用条数计算，Figure 6 按成功分析的邮件封数计算，
没有引用的邮件仍计入 Figure 6 的分母。原文匹配仅检查文字是否存在，不代表
引用必然支持判断，也不能将未匹配率直接解释为幻觉率。

本地原始 LLM Markdown 报告中的训练样本提示来自旧的通用报告模板；
`test_*` 报告实际对应 JSON 的 `input_file` 所记录的 `test.csv`。
原始实验文件按运行结果保留，没有为绘图修改其内容。
