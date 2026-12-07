# -*- coding: utf-8 -*-
"""
02_merge_sources.py
-------------------
指南二 · 第 3 步：多源数据整合

三个数据源的关系：
  - github_issues (主任务)  : 每条 issue 一个样本，labels 是监督信号
  - stackexchange_questions : 跨平台辅助，同领域提问（目标域）
  - hackernews_stories      : 社区热度信号（外部上下文）

整合方式：
  1. 以 github_clean 为主表，保留所有字段
  2. 按 repo 关键词（pandas/scikit-learn/matplotlib）聚合 stackexchange 和 hackernews
     的"月度社区热度"（该月同 tag/query 的提问数、评论数、points 总和），
     作为外部特征 join 回 issue 的 (repo, month) 上
  3. 输出 data/interim/issues_merged.csv
"""
import os
import json
import numpy as np
import pandas as pd

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW = os.path.join(BASE, "data", "raw")
INTERIM = os.path.join(BASE, "data", "interim")


def load_jsonl(name):
    with open(os.path.join(RAW, name), encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def repo_to_keyword(repo):
    """把 repo 名映射到 stackexchange tag / hackernews query 的关键词"""
    repo = (repo or "").lower()
    if "pandas" in repo:
        return "pandas"
    if "scikit-learn" in repo or "sklearn" in repo:
        return "scikit-learn"
    if "matplotlib" in repo:
        return "matplotlib"
    return None


def main():
    gh = pd.read_csv(os.path.join(INTERIM, "github_clean.csv"),
                     parse_dates=["created_at", "updated_at"])
    so = pd.DataFrame(load_jsonl("stackexchange_questions.jsonl"))
    hn = pd.DataFrame(load_jsonl("hackernews_stories.jsonl"))

    so["creation_date"] = pd.to_datetime(so["creation_date"], errors="coerce")
    hn["created_at"] = pd.to_datetime(hn["created_at"], errors="coerce")

    # ---- 主表派生 ----
    gh["keyword"] = gh["repo"].apply(repo_to_keyword)
    gh["month"] = gh["created_at"].dt.to_period("M").astype(str)
    gh["labels_list"] = gh["labels"].apply(eval)  # CSV 读回后是字符串 "[...]"
    gh["n_labels"] = gh["labels_list"].apply(len)

    # ---- stackexchange 月度热度 ----
    so["month"] = so["creation_date"].dt.to_period("M").astype(str)
    so_monthly = so.groupby(["tag", "month"]).agg(
        so_n_questions=("question_id", "count"),
        so_total_answers=("answer_count", "sum"),
        so_total_views=("view_count", "sum"),
    ).reset_index().rename(columns={"tag": "keyword"})

    # ---- hackernews 月度热度 ----
    hn["month"] = hn["created_at"].dt.to_period("M").astype(str)
    hn_monthly = hn.groupby(["query", "month"]).agg(
        hn_n_stories=("object_id", "count"),
        hn_total_points=("points", "sum"),
        hn_total_comments=("num_comments", "sum"),
    ).reset_index().rename(columns={"query": "keyword"})

    # ---- 左连接到 issue ----
    n_before = len(gh)
    merged = gh.merge(so_monthly, on=["keyword", "month"], how="left") \
               .merge(hn_monthly, on=["keyword", "month"], how="left")

    # 填充默认值
    for c in ["so_n_questions", "so_total_answers", "so_total_views"]:
        merged[c] = merged[c].fillna(0).astype(int)
    for c in ["hn_n_stories", "hn_total_points", "hn_total_comments"]:
        merged[c] = merged[c].fillna(0).astype(int)

    # ---- 匹配统计 ----
    n_with_so = (merged["so_n_questions"] > 0).sum()
    n_with_hn = (merged["hn_n_stories"] > 0).sum()
    print(f"主表 issue: {n_before}")
    print(f"  匹配到 stackexchange 月度热度: {n_with_so} ({n_with_so / n_before:.1%})")
    print(f"  匹配到 hackernews 月度热度:   {n_with_hn} ({n_with_hn / n_before:.1%})")
    print(f"  未匹配 issue: {n_before - n_with_so} (这些月份该关键词在 SO 无数据)")

    # 检查合并后是否重复
    dup = merged.duplicated(subset=["repo", "number"]).sum()
    print(f"  合并后重复 (repo, number): {dup}")

    merged.to_csv(os.path.join(INTERIM, "issues_merged.csv"), index=False, encoding="utf-8")
    print(f"\n输出: {os.path.join(INTERIM, 'issues_merged.csv')}, {len(merged)} 行, {merged.shape[1]} 列")


if __name__ == "__main__":
    main()
