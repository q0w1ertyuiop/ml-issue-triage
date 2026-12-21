"""数据源 3：Hacker News (Algolia) 搜索 API，采集技术话题社区热度。

入口: https://hn.algolia.com/api/v1/search_by_date
用途: 作为外部上下文信号——衡量某技术主题在社区中的"注意力"随时间的变化，
      用于检验"社区热度"能否解释 issue 的提交量与处置速度。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collect_common import fetch_json, write_jsonl  # noqa: E402

QUERIES = ["pandas", "scikit-learn", "matplotlib"]
PER_PAGE = 100
MAX_PAGES = 4
FROM_TS = 1546300800  # 2019-01-01
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "raw", "hackernews_stories.jsonl")


def main():
    rows = []
    seen = set()
    for q in QUERIES:
        for page in range(MAX_PAGES):
            payload = fetch_json(
                "https://hn.algolia.com/api/v1/search_by_date",
                params={
                    "query": q,
                    "tags": "story",
                    "hitsPerPage": PER_PAGE,
                    "page": page,
                    "numericFilters": "created_at_i>%d" % FROM_TS,
                },
                sleep=1.0,
            )
            hits = payload.get("hits", [])
            if not hits:
                break
            for h in hits:
                oid = h.get("objectID")
                if oid in seen:
                    continue
                seen.add(oid)
                rows.append({
                    "source": "hackernews",
                    "query": q,
                    "object_id": oid,
                    "title": h.get("title") or h.get("story_title") or "",
                    "created_at": h.get("created_at"),
                    "points": h.get("points") or 0,
                    "num_comments": h.get("num_comments") or 0,
                    # 不保存作者用户名，避免留存个人信息
                    "url": h.get("url"),
                    "hn_url": "https://news.ycombinator.com/item?id=" + str(oid),
                })
            print("[%s] page %d 累计 %d 条 (nbPages=%s)"
                  % (q, page, len(rows), payload.get("nbPages")))
    write_jsonl(OUT, rows)


if __name__ == "__main__":
    main()
