# -*- coding: utf-8 -*-
"""
01_inventory_and_quality.py
---------------------------
指南二 · 第 1、2 步：
  1) 盘点三个数据源（github_issues / stackexchange_questions / hackernews_stories）
     的记录数、覆盖范围、关键字段。
  2) 质量检查：完整性、重复、时间一致性、取值合理性，并对脏数据进行清洗。
  3) 输出：
       data/interim/inventory_summary.csv     各数据源盘点结果
       data/interim/quality_issues.csv        质量问题清单
       data/interim/github_clean.csv           清洗后的 GitHub issue 主表
       reports/figures/missing_by_field.png    字段缺失条形图
"""
import os
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW = os.path.join(BASE, "data", "raw")
INTERIM = os.path.join(BASE, "data", "interim")
FIG = os.path.join(BASE, "reports", "figures")
os.makedirs(INTERIM, exist_ok=True)
os.makedirs(FIG, exist_ok=True)


def load_jsonl(name):
    with open(os.path.join(RAW, name), encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def inventory(name, df, time_col=None):
    return {
        "source": name,
        "rows": len(df),
        "cols": df.shape[1],
        "fields": ", ".join(df.columns),
        "time_range": (str(df[time_col].min())[:10] + " ~ " + str(df[time_col].max())[:10]
                       if time_col and time_col in df else "-"),
    }


def main():
    gh = pd.DataFrame(load_jsonl("github_issues.jsonl"))
    so = pd.DataFrame(load_jsonl("stackexchange_questions.jsonl"))
    hn = pd.DataFrame(load_jsonl("hackernews_stories.jsonl"))

    gh["created_at"] = pd.to_datetime(gh["created_at"], errors="coerce")
    gh["updated_at"] = pd.to_datetime(gh["updated_at"], errors="coerce")
    so["creation_date"] = pd.to_datetime(so["creation_date"], errors="coerce")
    hn["created_at"] = pd.to_datetime(hn["created_at"], errors="coerce")

    # ---------- 1. 盘点 ----------
    inv = pd.DataFrame([
        inventory("github_issues.jsonl", gh, "created_at"),
        inventory("stackexchange_questions.jsonl", so, "creation_date"),
        inventory("hackernews_stories.jsonl", hn, "created_at"),
    ])
    inv.to_csv(os.path.join(INTERIM, "inventory_summary.csv"), index=False, encoding="utf-8")
    print("=== 数据盘点 ===")
    print(inv.to_string(index=False))

    # ---------- 2. 质量检查（以 GitHub 主表为重点） ----------
    problems = []

    # 2.1 缺失值
    miss = gh.isna().mean().round(3)
    for col, ratio in miss.items():
        if ratio > 0:
            problems.append({"field": col, "rule": "missing_ratio",
                             "value": float(ratio), "action": "见处理依据"})

    # 2.2 标题/正文为空字符串
    for col in ["title", "body"]:
        empty = (gh[col].fillna("").str.strip() == "").sum()
        problems.append({"field": col, "rule": "empty_string",
                         "value": int(empty), "action": "drop_if_title_empty"})

    # 2.3 重复 issue（repo + number 全相同）
    dup_mask = gh.duplicated(subset=["repo", "number"], keep="first")
    problems.append({"field": "number", "rule": "duplicate_by_repo_number",
                     "value": int(dup_mask.sum()), "action": "drop_duplicates"})

    # 2.4 updated_at < created_at
    bad_time = (gh["updated_at"] < gh["created_at"]).sum()
    problems.append({"field": "updated_at", "rule": "updated_lt_created",
                     "value": int(bad_time), "action": "swap_when_inverted"})

    # 2.5 state 取值合法？
    bad_state = (~gh["state"].isin(["open", "closed"])).sum()
    problems.append({"field": "state", "rule": "invalid_state",
                     "value": int(bad_state), "action": "drop"})

    # 2.6 把 PR 当 issue 抓进来的（is_pull_request=True）
    pr_count = gh["is_pull_request"].sum() if "is_pull_request" in gh else 0
    problems.append({"field": "is_pull_request", "rule": "pull_request_in_issues",
                     "value": int(pr_count), "action": "drop_pr"})

    qdf = pd.DataFrame(problems)
    qdf.to_csv(os.path.join(INTERIM, "quality_issues.csv"), index=False, encoding="utf-8")
    print("\n=== 质量问题清单 ===")
    print(qdf.to_string(index=False))

    # ---------- 3. 清洗 ----------
    before = len(gh)
    clean = gh.copy()

    # 3.1 删除 PR（issue 数据集不应包含 PR）
    if "is_pull_request" in clean:
        clean = clean[~clean["is_pull_request"]]

    # 3.2 标题为空的直接删除
    clean = clean.dropna(subset=["title"])
    clean = clean[clean["title"].str.strip() != ""]

    # 3.3 正文为空填占位符
    clean["body"] = clean["body"].fillna("").replace(r"^\s*$", "(no body)", regex=True)

    # 3.4 按 repo + number 去重
    clean = clean.drop_duplicates(subset=["repo", "number"], keep="first")

    # 3.5 时间倒置交换
    swap_mask = clean["updated_at"] < clean["created_at"]
    clean.loc[swap_mask, ["created_at", "updated_at"]] = \
        clean.loc[swap_mask, ["updated_at", "created_at"]].values

    after = len(clean)
    print(f"\n清洗 GitHub issue：{before} -> {after} (删除 {before - after} 行)")

    clean.to_csv(os.path.join(INTERIM, "github_clean.csv"), index=False, encoding="utf-8")

    # ---------- 4. 字段缺失图 ----------
    fig, ax = plt.subplots(figsize=(8, 4))
    key_fields = ["title", "body", "state", "repo", "created_at", "updated_at", "labels"]
    miss_key = gh.isna().mean().reindex([c for c in key_fields if c in gh.columns])
    miss_key.plot.bar(ax=ax, color="#4C78A8")
    ax.set_title("Missing ratio by field (github_issues.jsonl, raw)")
    ax.set_ylabel("missing ratio")
    plt.tight_layout()
    plt.savefig(os.path.join(FIG, "missing_by_field.png"), dpi=120)
    plt.close()


if __name__ == "__main__":
    main()
