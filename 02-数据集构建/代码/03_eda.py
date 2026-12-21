# -*- coding: utf-8 -*-
"""
03_eda.py
---------
指南二 · 第 4 步：围绕"issue 类型分类（bug/performance/docs/feature/maintenance）"任务，
提 6 个分析问题，每个配一张图或统计输出，写到 reports/figures/ 与 reports/eda_summary.csv。
"""
import os
import json
import re
import pandas as pd
import matplotlib.pyplot as plt

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
INTERIM = os.path.join(BASE, "data", "interim")
FIG = os.path.join(BASE, "reports", "figures")
os.makedirs(FIG, exist_ok=True)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

# 与 build_dataset.py 保持一致的类型映射规则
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


def main():
    df = pd.read_csv(os.path.join(INTERIM, "issues_merged.csv"),
                     parse_dates=["created_at", "updated_at"])
    df["labels_list"] = df["labels_list"].apply(eval)
    df["type"] = df["labels_list"].apply(map_type)
    df["title_len"] = df["title"].fillna("").str.len()

    findings = []

    # ---- Q1: type 分布（5 类） ----
    typed = df[df["type"].notna()]
    counts = typed["type"].value_counts()
    fig, ax = plt.subplots(figsize=(7, 4))
    counts.plot.bar(ax=ax, color="#4C78A8")
    ax.set_title("Q1. Issue type 分布（5 类，仅含已打标样本）")
    ax.set_ylabel("# issues")
    plt.tight_layout(); plt.savefig(os.path.join(FIG, "q1_type_dist.png"), dpi=120); plt.close()
    findings.append(("Q1 type 分布",
                     f"共 {len(typed)} 条有 label 的 issue, 5 类分布: "
                     f"{counts.to_dict()}; 占比最高类 = {counts.index[0]} ({counts.iloc[0] / counts.sum():.1%})"))

    # ---- Q2: 不同 repo 的问题量与 open 率 ----
    repo_stat = df.groupby("repo").agg(n=("number", "count"),
                                       open_rate=("state", lambda s: (s == "open").mean()))
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(repo_stat.index, repo_stat["n"], color="#72B7B2")
    ax2 = ax.twinx()
    ax2.plot(repo_stat.index, repo_stat["open_rate"], "o-", color="#E45756")
    ax.set_title("Q2. 各 repo 问题量 vs open 率")
    ax.set_ylabel("# issues"); ax2.set_ylabel("open rate")
    plt.setp(ax.get_xticklabels(), rotation=20, ha="right")
    plt.tight_layout(); plt.savefig(os.path.join(FIG, "q2_repo.png"), dpi=120); plt.close()
    findings.append(("Q2 repo 差异",
                     f"最多问题仓库 {repo_stat['n'].idxmax()}({repo_stat['n'].max()}), "
                     f"open 率范围 {repo_stat['open_rate'].min():.1%}~{repo_stat['open_rate'].max():.1%}"))

    # ---- Q3: comments 数与 state 关系 ----
    fig, ax = plt.subplots(figsize=(6, 4))
    df.boxplot(column="comments", by="state", ax=ax)
    ax.set_title("Q3. 评论数 vs 状态")
    plt.suptitle("")
    plt.tight_layout(); plt.savefig(os.path.join(FIG, "q3_comments_state.png"), dpi=120); plt.close()
    med = df.groupby("state")["comments"].median()
    findings.append(("Q3 评论-状态",
                     f"closed 中位评论={med.get('closed', 0):.0f}, open 中位={med.get('open', 0):.0f}"))

    # ---- Q4: 标题长度分布 ----
    fig, ax = plt.subplots(figsize=(7, 4))
    df["title_len"].plot.hist(bins=40, ax=ax, color="#F58518")
    ax.set_title("Q4. 标题长度分布")
    ax.set_xlabel("chars")
    plt.tight_layout(); plt.savefig(os.path.join(FIG, "q4_title_len.png"), dpi=120); plt.close()
    findings.append(("Q4 标题长度",
                     f"mean={df['title_len'].mean():.0f}, p95={df['title_len'].quantile(0.95):.0f}"))

    # ---- Q5: 月度新建 issue 趋势 ----
    monthly = df.groupby(df["created_at"].dt.to_period("M").astype(str)).size()
    fig, ax = plt.subplots(figsize=(8, 4))
    monthly.plot(ax=ax, color="#54A24B", marker="o")
    ax.set_title("Q5. 月度新建 issue 趋势")
    plt.tight_layout(); plt.savefig(os.path.join(FIG, "q5_monthly.png"), dpi=120); plt.close()
    findings.append(("Q5 时间趋势",
                     f"峰值月份 {monthly.idxmax()} = {monthly.max()} 条; "
                     f"时间范围 {monthly.index[0]} ~ {monthly.index[-1]}"))

    # ---- Q6: StackExchange 月度热度与 GitHub issue 量的关系 ----
    fig, ax = plt.subplots(figsize=(7, 4))
    monthly_so = df.groupby("month").agg(gh_issues=("number", "count"),
                                         so_q=("so_n_questions", "mean"))
    ax.scatter(monthly_so["so_q"], monthly_so["gh_issues"], color="#B279A2")
    ax.set_xlabel("StackExchange 月度提问数")
    ax.set_ylabel("GitHub 月度 issue 数")
    ax.set_title("Q6. SO 社区热度 vs GitHub issue 提交量")
    plt.tight_layout(); plt.savefig(os.path.join(FIG, "q6_so_vs_gh.png"), dpi=120); plt.close()
    corr = monthly_so["so_q"].corr(monthly_so["gh_issues"])
    findings.append(("Q6 跨源相关性",
                     f"SO 月度提问数 vs GitHub issue 数, 相关系数 r = {corr:.2f}"))

    pd.DataFrame(findings, columns=["question", "finding"]).to_csv(
        os.path.join(BASE, "reports", "eda_summary.csv"), index=False, encoding="utf-8")
    for q, f in findings:
        print(f"{q}: {f}")


if __name__ == "__main__":
    main()
