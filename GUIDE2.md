# 指南二 · 运行说明（数据集构建阶段）

本文件是《机器学习实战项目指南（二）》的运行说明。代码脚本位于 `src/01~05`，按顺序执行即可。

## 流水线顺序

```bash
# 0. （指南一已完成）三源采集，原始数据已在 data/raw/：
#      - github_issues.jsonl        主任务数据（GitHub issue，含 labels 数组）
#      - stackexchange_questions.jsonl   跨平台辅助（Stack Overflow 提问）
#      - hackernews_stories.jsonl    社区热度信号（Hacker News 故事）

# 1. 数据盘点 + 质量检查 + 清洗（输出 data/interim/）
python src/01_inventory_and_quality.py

# 2. 多源整合：把 StackExchange / HackerNews 的月度热度 join 回 GitHub issue
python src/02_merge_sources.py

# 3. 探索性数据分析（输出 6 张图到 reports/figures/）
python src/03_eda.py

# 4. 构建 5 套候选数据集（输出 data/processed/C1~C5）
python src/04_build_candidates.py

# 5. 最终数据集时间切分（输出 data/processed/final/）
python src/05_finalize.py
```

## 候选数据集

| 候选集 | 说明 | 用途 |
| --- | --- | --- |
| C1_baseline | 清洗+整合全量 issue（含无 label） | 分析 / 半监督 |
| C2_typed_only | 5 类有 label issue（bug/performance/docs/feature/maintenance） | ★ 主建模集 |
| C3_binary_bug | 二分类 bug vs 非 bug | 缺陷检测实验 |
| C4_active_only | 仅 comments≥2 的活跃 issue | 活跃度影响分析 |
| C5_repo_stratified | 按 repo 分层，每仓最多 200 条 | 跨仓库泛化实验 |

## 最终数据集

- 选用 `C2_typed_only`，按 `created_at` 时间升序切分 train/val/test = 6:2:2
- 字段说明见 `data/processed/final/fields.csv`
- 划分记录见 `data/processed/final/split_record.csv`

## 输出目录

```
data/interim/
  inventory_summary.csv      数据盘点
  quality_issues.csv         质量问题清单
  github_clean.csv            清洗后主表
  issues_merged.csv           整合后主表
data/processed/
  C1_baseline.csv ~ C5_repo_stratified.csv
  final/{train,val,test}.csv + fields.csv + split_record.csv
reports/
  figures/                    EDA 图表
  eda_summary.csv             分析问题与发现
  candidate_compare.csv       候选集对比表
  dataset_report.docx         数据集报告
```

## 环境

- Python 3.12，依赖见 requirements.txt（pandas, matplotlib）
