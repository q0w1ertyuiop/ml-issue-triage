# 02-数据集构建（实践指南二）

在阶段一采集的原始数据基础上，做数据清洗、质量校验、候选集构造与最终划分，产出可供建模的标准化数据集。

## 目录内容
- `代码/01_inventory_and_quality.py` —— 字段盘点与质量校验（缺失率、重复、异常值）。
- `代码/02_merge_sources.py` —— 多源数据合并对齐。
- `代码/03_eda.py` —— 探索性统计，生成 `代码/figures/` 下的 EDA 图表。
- `代码/04_build_candidates.py` —— 构造 5 个候选数据集 C1~C5。
- `代码/05_finalize.py` —— 选定最终数据集并按时间 6:2:2 切分 train/val/test。
- `代码/run_guide2.py` —— 一键运行脚本。
- `代码/figures/*.png` —— EDA 图（缺失率、类型分布、仓库分布、评论/状态、标题长度、月度趋势、SO vs GH）。
- `interim/` —— 清洗后的中间 CSV。
- `processed/*.csv` —— 5 个候选集 + 汇总表。
- `processed/final/{train,val,test}.csv` —— **最终建模数据集（时间切分）**。
- `eda_summary.csv`、`dataset_report.docx` —— 数据集统计与阶段报告。

## 复现
```powershell
python 代码\run_guide2.py
```

## 关键结论
- 最终建模样本：有类型标签的 issue，输入特征为 **issue 标题**（经探查正文多为模板化占位文本，无类别信号，故弃用）。
- 按创建时间 6:2:2 切分，避免未来信息泄漏。
- 五类样本量不均衡（bug 最多、performance 最少），建模时用 `class_weight=balanced` 处理。
