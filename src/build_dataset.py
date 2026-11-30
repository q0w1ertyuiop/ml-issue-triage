"""把三个数据源整理成可供建模的数据，并产出探索性统计。

输出:
  data/processed/github_issues.csv   对齐标签后的 issue 表（建模主表）
  data/processed/summary.json        探索性统计（报告中的数字均来自这里）
"""
import json
import os
import re
import statistics
from collections import Counter

import pandas as pd

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RAW = os.path.join(BASE, "data", "raw")
PROC = os.path.join(BASE, "data", "processed")
os.makedirs(PROC, exist_ok=True)

# 三个仓库的标签体系不一致，这里按关键词映射到统一的问题类型
TYPE_RULES = [
    ("bug", ["bug", "regression", "crash", "defect", "confirmed bug"]),
    ("performance", ["performance", "perf", "memory usage"]),
    ("docs", ["documentation", "docs", "documentation improvement", "string"]),
    ("feature", ["new feature", "enhancement", "feature request", "api design", "rfc"]),
    ("maintenance", ["maintenance", "build", "ci", "infrastructure", "deprecat"]),
]
FENCE_RE = re.compile(r"```.*?```", re.S)
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
URL_RE = re.compile(r"https?://\S+")
CHECKBOX_RE = re.compile(r"^\s*[-*]\s*\[[ xX]\]\s*.*$", re.M)
WS_RE = re.compile(r"[ \t]+")


def load_jsonl(name):
    path = os.path.join(RAW, name)
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def clean_text(text):
    text = COMMENT_RE.sub(" ", text or "")
    text = FENCE_RE.sub(" ", text)
    text = CHECKBOX_RE.sub(" ", text)
    text = URL_RE.sub(" ", text)
    text = text.replace("\r", " ").replace("\n", " ")
    return WS_RE.sub(" ", text).strip()


def map_type(labels):
    """按优先级把仓库自有标签映射成统一类型；无法判断时返回 None。"""
    low = [lb.lower() for lb in labels]
    for type_name, kws in TYPE_RULES:
        for lb in low:
            if any(kw in lb for kw in kws):
                return type_name
    return None


def percentile(values, p):
    if not values:
        return None
    values = sorted(values)
    idx = int(round((len(values) - 1) * p / 100.0))
    return round(values[idx], 2)


def main():
    gh = load_jsonl("github_issues.jsonl")
    so = load_jsonl("stackexchange_questions.jsonl")
    hn = load_jsonl("hackernews_stories.jsonl")

    # ---------- GitHub: 标签对齐与整理 ----------
    df = pd.DataFrame(gh)
    df = df.drop_duplicates(subset=["repo", "number"])
    df["text"] = (df["title"].fillna("") + " " + df["body"].fillna("")).map(clean_text)
    df["text_len"] = df["text"].str.len()
    df["title_len"] = df["title"].str.len()
    df["raw_body_len"] = df["body"].fillna("").str.len()
    df["num_labels"] = df["labels"].map(len)
    df["type"] = df["labels"].map(map_type)
    df["created_at"] = pd.to_datetime(df["created_at"], errors="coerce")
    df["closed_at"] = pd.to_datetime(df["closed_at"], errors="coerce")
    df["resolution_days"] = (df["closed_at"] - df["created_at"]).dt.total_seconds() / 86400.0
    df["has_checkbox"] = df["body"].fillna("").str.contains(r"- \[[ xX]\]", regex=True)
    df["has_code"] = df["body"].fillna("").str.contains("```", regex=False)
    df["has_traceback"] = df["body"].fillna("").str.contains("Traceback", regex=False)

    labeled = df[df["type"].notna()].copy()
    out_csv = os.path.join(PROC, "github_issues.csv")
    df.to_csv(out_csv, index=False, encoding="utf-8-sig")

    # ---------- 探索性统计 ----------
    repo_stats = {}
    for repo, sub in df.groupby("repo"):
        typed = sub[sub["type"].notna()]
        repo_stats[repo] = {
            "issues": int(len(sub)),
            "typed": int(len(typed)),
            "label_coverage": round(len(typed) / max(len(sub), 1), 3),
            "type_dist": {k: int(v) for k, v in typed["type"].value_counts().items()},
            "open_ratio": round(float((sub["state"] == "open").mean()), 3),
            "median_text_len": int(sub["text_len"].median()),
        }

    gh_summary = {
        "rows": int(len(df)),
        "repos": repo_stats,
        "date_range": [str(df["created_at"].min().date()), str(df["created_at"].max().date())],
        "label_coverage": round(len(labeled) / len(df), 3),
        "type_dist": {k: int(v) for k, v in labeled["type"].value_counts().items()},
        "missing_body": int((df["raw_body_len"] == 0).sum()),
        "has_checkbox_ratio": round(float(df["has_checkbox"].mean()), 3),
        "has_code_ratio": round(float(df["has_code"].mean()), 3),
        "has_traceback_ratio": round(float(df["has_traceback"].mean()), 3),
        "text_len_p50_p90_p99": [percentile(df["text_len"].tolist(), p) for p in (50, 90, 99)],
        "text_len_max": int(df["text_len"].max()),
        "open_ratio": round(float((df["state"] == "open").mean()), 3),
        "resolution_days_median": round(float(df["resolution_days"].dropna().median()), 2),
        "resolution_days_p90": percentile(df["resolution_days"].dropna().tolist(), 90),
        "closed_within_7d_ratio": round(float((df["resolution_days"].dropna() <= 7).mean()), 3),
        "duplicate_titles": int(df["title"].duplicated().sum()),
        "label_vocab_size": int(len({lb for labels in df["labels"] for lb in labels})),
        "type_by_repo": {
            repo: {k: round(v / max(sum(s["type_dist"].values()), 1), 3) for k, v in s["type_dist"].items()}
            for repo, s in repo_stats.items()
        },
    }

    # ---------- Stack Overflow ----------
    odf = pd.DataFrame(so)
    odf["body_len"] = odf["body"].fillna("").map(lambda t: len(clean_text(t)))
    odf["creation_date"] = pd.to_datetime(odf["creation_date"], errors="coerce", utc=True)
    so_summary = {
        "rows": int(len(odf)),
        "answered_ratio": round(float(odf["is_answered"].mean()), 3),
        "accepted_ratio": round(float(odf["accepted_answer_id"].notna().mean()), 3),
        "answer_count_median": float(odf["answer_count"].median()),
        "answer_count_p90": percentile(odf["answer_count"].tolist(), 90),
        "score_median": float(odf["score"].median()),
        "view_count_median": float(odf["view_count"].median()),
        "body_len_p50_p90": [percentile(odf["body_len"].tolist(), p) for p in (50, 90)],
        "by_tag": {k: int(v) for k, v in odf["tag"].value_counts().items()},
        "date_range": [str(odf["creation_date"].min().date()), str(odf["creation_date"].max().date())],
        "has_code_ratio": round(float(odf["body"].fillna("").str.contains("<code>").mean()), 3),
    }

    # ---------- Hacker News ----------
    hdf = pd.DataFrame(hn)
    hdf["created_at"] = pd.to_datetime(hdf["created_at"], errors="coerce", utc=True)
    hdf["year"] = hdf["created_at"].dt.year
    hn_summary = {
        "rows": int(len(hdf)),
        "by_query": {k: int(v) for k, v in hdf["query"].value_counts().items()},
        "points_median": float(hdf["points"].median()),
        "points_p90": percentile(hdf["points"].tolist(), 90),
        "comments_median": float(hdf["num_comments"].median()),
        "date_range": [str(hdf["created_at"].min().date()), str(hdf["created_at"].max().date())],
        "by_year": {str(int(k)): int(v) for k, v in hdf["year"].value_counts().sort_index().items()},
    }

    # ---------- 跨源可用性 ----------
    gh_month = df["created_at"].dt.to_period("M").value_counts().sort_index()
    so_month = odf["creation_date"].dt.tz_localize(None).dt.to_period("M").value_counts().sort_index()
    overlap = set(str(x) for x in gh_month.index) & set(str(x) for x in so_month.index)
    cross = {
        "month_overlap": len(overlap),
        "gh_months": len(gh_month),
        "so_months": len(so_month),
        "sample_overlap": sorted(overlap)[-6:],
    }

    # 挑一条真实样本用于说明"数据如何支撑任务"
    cand = labeled[(labeled["type"] == "bug") & (labeled["text_len"].between(600, 1500))]
    sample = cand.iloc[0] if len(cand) else labeled.iloc[0]
    sample_payload = {
        "repo": sample["repo"],
        "number": int(sample["number"]),
        "title": sample["title"],
        "body_excerpt": clean_text(sample["body"])[:600],
        "labels": sample["labels"],
        "mapped_type": sample["type"],
        "created_at": str(sample["created_at"]),
        "closed_at": str(sample["closed_at"]),
        "resolution_days": None if pd.isna(sample["resolution_days"]) else round(float(sample["resolution_days"]), 2),
        "comments": int(sample["comments"]),
        "url": sample["url"],
        "text_len": int(sample["text_len"]),
        "has_code": bool(sample["has_code"]),
        "has_traceback": bool(sample["has_traceback"]),
    }

    summary = {
        "generated_from": ["data/raw/github_issues.jsonl", "data/raw/stackexchange_questions.jsonl",
                           "data/raw/hackernews_stories.jsonl"],
        "github": gh_summary,
        "stackoverflow": so_summary,
        "hackernews": hn_summary,
        "cross_source": cross,
        "sample_issue": sample_payload,
    }
    with open(os.path.join(PROC, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
