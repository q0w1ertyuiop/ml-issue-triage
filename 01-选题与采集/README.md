# 01-选题与采集（实践指南一）

## 题目
**开源社区 Issue 智能分诊**：给定开源仓库用户提交的 issue 标题与正文，自动判断它属于哪一类问题（bug / feature / docs / performance / maintenance），并研究该分类器能否跨仓库、跨平台迁移。

## 目录内容
- `开题报告_开源社区Issue智能分诊.docx`、`开题报告_proposal/` —— 开题报告。
- `代码/collect_common.py` —— HTTP 请求封装（统一 UA、指数退避重试、限流等待）。
- `代码/collect_github.py` —— 数据源1：GitHub Search API 采集 issue（主数据）。
- `代码/collect_stackexchange.py` —— 数据源2：Stack Overflow 提问（跨平台迁移目标域）。
- `代码/collect_hackernews.py` —— 数据源3：Hacker News 社区热度（外部信号）。
- `代码/build_dataset.py` —— 标签对齐、文本清洗、探索性统计。
- `代码/baseline_check.py` —— 预实验：时间划分 / 跨仓库迁移可行性。
- `数据/raw/*.jsonl` —— 三个数据源采集到的原始记录（每行一条 JSON）。
- `summary.json`、`baseline_check.json` —— 数据统计与预实验结果。

## 复现
```powershell
pip install -r ../requirements.txt
python 代码\collect_github.py
python 代码\collect_stackexchange.py
python 代码\collect_hackernews.py
python 代码\build_dataset.py
python 代码\baseline_check.py
```

## 主要结果
- GitHub issue 3000 条，Stack Overflow 提问 1466 条，Hacker News story 770 条。
- 经关键词规则对齐后 68.5% 的 issue 落入五类（bug 890 / feature 432 / docs 405 / maintenance 261 / performance 67）。
- 预实验：同仓库内词袋+逻辑回归 Macro-F1 约 0.70，跨仓库留出后下降 10~20 个点 → 确定「跨仓库迁移」为后续研究重点。
