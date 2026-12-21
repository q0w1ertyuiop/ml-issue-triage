# -*- coding: utf-8 -*-
"""
04_build_candidates.py
----------------------
指南二 · 第 5 步：基于 EDA 发现，构建 5 套有实质差异的候选数据集：

  C1_baseline        : 清洗+整合后的全部 issue（含无 label），保留原始 5 类标签
  C2_typed_only      : 只保留能映射到 5 类的有 label issue（监督学习主集）
  C3_binary_bug      : 二分类任务：bug vs 非 bug（从 C2 派生）
  C4_active_only     : 只保留 comments >= 2 的活跃 issue（EDA-Q3）
  C5_repo_stratified : 按 repo 分层抽样，每 repo 最多 N 条（EDA-Q2）

每套都写到 data/processed/<name>.csv，并汇总到 reports/candidate_compare.csv。
"""
import os
import pandas as pd

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
INTERIM = os.path.join(BASE, "data", "interim")
PROC = os.path.join(BASE, "data", "processed")
os.makedirs(PROC, exist_ok=True)

TYPE_RULES = [
    ("bug", ["bug", "regression", "crash", "defect", "confirmed bug"]),
    ("performance", ["performance", "perf", "memory usage"]),
    ("docs", ["documentation", "docs", "documentation improvement", "string"]),
    ("feature", ["new feature", "enhancement", "feature request", "api design", "rfc"]),
    ("maintenance", ["maintenance", "build", "ci", "infrastructure", "deprecat"]),
]

def map_type(labels):
    low = [str(lb).lower() for lb in labels]
    for type_name, kws in TYPE_RULES:
        for lb in low:
            if any(kw in lb for kw in kws):
                return type_name
    return None


def save(df, name, desc, basis):
    path = os.path.join(PROC, f"{name}.csv")
    df.to_csv(path, index=False, encoding="utf-8")
    return {
        "candidate": name,
        "rows": len(df),
        "cols": df.shape[1],
        "desc": desc,
        "basis": basis,
        "type_dist": df["type"].value_counts().to_dict() if "type" in df else "-",
    }


def main():
    df = pd.read_csv(os.path.join(INTERIM, "issues_merged.csv"),
                     parse_dates=["created_at", "updated_at"])
    df["labels_list"] = df["labels_list"].apply(eval)
    df["type"] = df["labels_list"].apply(map_type)

    rows = []

    # C1 baseline: 全部清洗后 issue
    rows.append(save(df, "C1_baseline",
                     "清洗+整合全量 issue（含无 label）",
                     "基线：保留所有样本，用于分析和半监督实验"))

    # C2 typed_only: 5 类有 label
    c2 = df[df["type"].notna()].copy()
    rows.append(save(c2, "C2_typed_only",
                     "只保留能映射到 5 类的有 label issue",
                     "EDA-Q1: 监督学习主集"))

    # C3 binary_bug: bug vs non-bug
    c3 = c2.copy()
    c3["label_binary"] = (c3["type"] == "bug").astype(int)
    rows.append(save(c3, "C3_binary_bug",
                     "二分类：bug(1) vs 非 bug(0)",
                     "派生任务：缺陷检测"))

    # C4 active_only: comments >= 2
    c4 = df[df["comments"] >= 2].copy()
    rows.append(save(c4, "C4_active_only",
                     "只保留评论数 >=2 的活跃 issue",
                     "EDA-Q3: 评论数与状态强相关"))

    # C5 repo_stratified: 每 repo 最多 200 条
    cap = 200
    c5 = df.groupby("repo", group_keys=False) \
           .apply(lambda g: g.sample(n=min(len(g), cap), random_state=42))
    rows.append(save(c5, "C5_repo_stratified",
                     f"按 repo 分层，每 repo 最多 {cap} 条",
                     "EDA-Q2: 跨仓库分布不均"))

    cmp_df = pd.DataFrame(rows)
    cmp_df.to_csv(os.path.join(BASE, "reports", "candidate_compare.csv"),
                  index=False, encoding="utf-8")
    print(cmp_df[["candidate", "rows", "desc"]].to_string(index=False))


if __name__ == "__main__":
    main()
