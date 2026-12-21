"""数据源 1：GitHub REST API，采集三个开源仓库的历史 issue（主数据）。

入口: https://api.github.com/search/issues（限定 type:issue，避免混入 Pull Request）
思路: 按创建时间倒序分页拉取，保留标题/正文/标签/状态/时间/评论数等字段。
注意: 未认证的 search 接口限流约 10 次/分钟，脚本因此放慢请求节奏。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collect_common import fetch_json, write_jsonl  # noqa: E402

REPOS = [
    "pandas-dev/pandas",
    "scikit-learn/scikit-learn",
    "matplotlib/matplotlib",
]
PER_PAGE = 100
MAX_PAGES = 10
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "raw", "github_issues.jsonl")


def slim(item, repo):
    return {
        "source": "github",
        "repo": repo,
        "number": item["number"],
        "title": item.get("title") or "",
        "body": item.get("body") or "",
        "labels": [lb["name"] for lb in item.get("labels", [])],
        "state": item.get("state"),
        "state_reason": item.get("state_reason"),
        "created_at": item.get("created_at"),
        "closed_at": item.get("closed_at"),
        "updated_at": item.get("updated_at"),
        "comments": item.get("comments", 0),
        "is_pull_request": "pull_request" in item,
        "author_association": item.get("author_association"),
        "url": item.get("html_url"),
    }


def main():
    rows = []
    for repo in REPOS:
        try:
            meta = fetch_json("https://api.github.com/repos/" + repo)
            print("%s: stars=%s open_issues=%s" % (repo, meta.get("stargazers_count"), meta.get("open_issues_count")))
        except Exception as exc:  # noqa: BLE001
            print("%s: 仓库元数据获取失败 %s" % (repo, exc))
        kept = 0
        for page in range(1, MAX_PAGES + 1):
            payload = fetch_json(
                "https://api.github.com/search/issues",
                params={
                    "q": "repo:%s type:issue" % repo,
                    "sort": "created",
                    "order": "desc",
                    "per_page": PER_PAGE,
                    "page": page,
                },
                sleep=7.0,
            )
            items = payload.get("items", [])
            if not items:
                break
            for it in items:
                row = slim(it, repo)
                if row["is_pull_request"]:
                    continue
                rows.append(row)
                kept += 1
            print("%s: page %d -> 本仓库累计 %d 条" % (repo, page, kept))
        print("%s: 保留 issue %d 条" % (repo, kept))
    write_jsonl(OUT, rows)


if __name__ == "__main__":
    main()
