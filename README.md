# ML Issue Triage：开源社区 Issue 智能分诊与跨平台文本迁移

课程项目《机器学习项目实战》实践指南（一）的开题阶段代码仓库。

- 仓库地址：https://github.com/q0w1ertyuiop/ml-issue-triage
- 作者：王正（2415070120）
- 提交材料：`docs/开题报告_开源社区Issue智能分诊.docx`、`docs/proposal/proposal.html`

目标：给定一个开源仓库中用户提交的 issue 标题与正文，预测它属于哪一类问题
（bug / feature / docs / performance / maintenance），并进一步研究该分类器能否从
一个仓库迁移到另一个仓库、从 issue 迁移到 Stack Overflow 提问。

## 目录结构

```
ml-issue-triage/
├─ README.md
├─ requirements.txt
├─ src/
│  ├─ collect_common.py        HTTP 请求封装（统一 UA、指数退避重试、限流等待）
│  ├─ collect_github.py        数据源 1：GitHub Search API 采集 issue
│  ├─ collect_stackexchange.py 数据源 2：Stack Overflow 提问
│  ├─ collect_hackernews.py    数据源 3：Hacker News 社区热度
│  ├─ build_dataset.py         标签对齐、文本清洗、探索性统计
│  └─ baseline_check.py        预实验：时间划分 / 跨仓库迁移
├─ data/
│  ├─ raw/                     采集到的原始 JSONL（每行一条记录）
│  └─ processed/               对齐后的 CSV、统计 summary.json、预实验结果
└─ docs/                       开题报告（HTML / DOCX）
```

## 数据源

| # | 数据源 | 入口 | 采集方式 | 采集范围 | 采集数量 | 用途 |
|---|--------|------|----------|----------|----------|------|
| 1 | GitHub Issue | `https://api.github.com/search/issues` | `collect_github.py`，按创建时间倒序分页 | pandas / scikit-learn / matplotlib，各 10 页 × 100 条 | 3000 条 issue | 主数据，建模与评估 |
| 2 | Stack Overflow | `https://api.stackexchange.com/2.3/questions` | `collect_stackexchange.py`，按标签分页，`filter=withbody` | 标签 pandas / scikit-learn / matplotlib，各 5 页 × 100 条 | 1466 条提问 | 跨平台迁移目标域、表述差异对照 |
| 3 | Hacker News | `https://hn.algolia.com/api/v1/search_by_date` | `collect_hackernews.py`，按关键词 + 时间过滤分页 | 三个技术关键词，2019-01-01 起 | 770 条 story | 社区注意力这一外部信号 |

采集时间：2026-11-30。数据仅用于课程学习，采集遵守各平台公开接口的速率限制与服务条款。

## 快速开始

```bash
python --version           # 脚本在 Python 3.7 下验证通过
pip install -r requirements.txt

python src/collect_github.py
python src/collect_stackexchange.py
python src/collect_hackernews.py
python src/build_dataset.py
python src/baseline_check.py
```

说明：

- GitHub 未认证时 search 接口约 10 次/分钟，脚本已放慢节奏；如有 token，可设置
  `GITHUB_TOKEN` 环境变量提高配额（脚本会自动带上）。
- Stack Exchange 未认证时每日配额 300 次，本采集共消耗约 17 次。
- Hacker News 与 Open-Meteo 类公开接口无需密钥。

## 当前结果

数据统计（`data/processed/summary.json`）：

- GitHub issue 3000 条，2024-09-24 至 2026-11-30，297 种原始标签；
  经关键词规则对齐后 68.5% 的 issue 落入五类（bug 890、feature 432、docs 405、
  maintenance 261、performance 67）。
- 正文长度中位数 940 字符，90 分位 2413 字符；64.2% 含代码块，26.8% 含 issue 模板勾选项。
- 已关闭 issue 的处理时长中位数 6.12 天，90 分位 124.32 天；52.2% 在一周内关闭。

预实验（`data/processed/baseline_check.json`，2041 条有类型标签的样本）：

| 划分 | 多数类基线 Acc / Macro-F1 | 词袋+逻辑回归 | 词袋+线性SVM |
|------|---------------------------|----------------|---------------|
| 时间划分（2026 前训练，2026 后测试） | 0.481 / 0.130 | 0.846 / 0.697 | 0.845 / 0.722 |
| 跨仓库（留出 matplotlib） | 0.170 / 0.058 | 0.704 / 0.583 | 0.712 / 0.614 |
| 跨仓库（留出 scikit-learn） | 0.457 / 0.125 | 0.649 / 0.533 | 0.690 / 0.582 |

结论：同一仓库内文本分类显著优于基线；换成没见过的仓库后 macro-F1 下降 10–20 个点，
说明"跨仓库迁移"是值得作为项目重点研究的问题。

## 数据字段

`data/processed/github_issues.csv` 主要字段：

| 字段 | 含义 |
|------|------|
| `repo` / `number` | 仓库与 issue 编号 |
| `title` / `body` | 原始标题与正文 |
| `text` | 清洗后用于建模的文本（去代码块、HTML 注释、模板勾选、URL） |
| `labels` | 仓库原始标签列表 |
| `type` | 对齐到统一类型后的标签（bug / feature / docs / performance / maintenance） |
| `state` / `state_reason` | 开闭状态与关闭原因 |
| `created_at` / `closed_at` / `resolution_days` | 创建、关闭时间与处理时长 |
| `comments` | 评论数 |
| `has_code` / `has_checkbox` / `has_traceback` | 模板化、含代码、含报错栈等结构信号 |


---

## 指南三 · 建模实验（本次新增）

在指南二数据集（data/processed/final/{train,val,test}.csv，时间切分 6:2:2）基础上完成模型训练、比较、改进与最终测试。

### 新增文件

| 路径 | 说明 |
| --- | --- |
| src/06_modeling.py | 建模主脚本（9 个步骤一次跑完） |
| models/final_model.joblib | 入选模型（LogisticRegression + TF-IDF） |
| 
eports/results/all_results.csv | 全部实验结果汇总 |
| 
eports/results/predictions_val.csv | 验证集逐样本预测 |
| 
eports/results/step5_case_analysis.csv | 代表性案例 |
| 
eports/results/step7_stability.csv | 稳定性检验 |
| 
eports/results/step8_class_report.csv | 最终测试逐类报告 |
| 
eports/建模实验报告_开源Issue智能分诊.docx | 建模实验报告 |

### 复现

\\ash
pip install -r requirements.txt   # 需 scikit-learn, pandas, numpy, joblib
python src/06_modeling.py
\
### 最终结果

- 任务：issue 五分类（bug / feature / docs / performance / maintenance）
- 输入：issue 标题 + TF-IDF(1~2)（经探查正文为模板化占位文本，无类别信号）
- 参照方法：多数类基线（Acc=0.3182, Macro-F1=0.0966）
- 比较 6 种 ML 方法（默认参数），并对 LinearSVC / LogisticRegression 调参
- 入选模型：LogisticRegression(C=0.3, class_weight=balanced)
- 最终测试（预留 test 集）：**Accuracy = 0.2131，Macro-F1 = 0.1964**

### 局限

本数据集正文为模板化占位文本，模型主要依赖标题，绝对准确率仅略高于随机猜测（20%）。后续改进方向：恢复完整正文、引入结构化特征（实验证明可把 Macro-F1 提升至 0.23）、在真实 issue 上重训。详见建模实验报告。
