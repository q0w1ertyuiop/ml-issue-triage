"""数据源 2：Stack Exchange API，采集 Stack Overflow 上同技术栈的提问（跨平台辅助数据）。

入口: https://api.stackexchange.com/2.3/questions
用途: ① 提供同领域的"问题描述"文本，用于分析 GitHub issue 与社区提问的表述差异；
      ② 作为跨平台迁移实验的目标域（在 issue 上训练，能否迁移到社区提问）。
"""
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collect_common import fetch_json, write_jsonl  # noqa: E402

TAGS = ["pandas", "scikit-learn", "matplotlib"]
PER_PAGE = 100
MAX_PAGES = 5
SITE = "stackoverflow"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "raw", "stackexchange_questions.jsonl")


def main():
    rows = []
    seen = set()
    for tag in TAGS:
        for page in range(1, MAX_PAGES + 1):
            payload = fetch_json(
                "https://api.stackexchange.com/2.3/questions",
                params={
                    "site": SITE,
                    "tagged": tag,
                    "sort": "creation",
                    "order": "desc",
                    "pagesize": PER_PAGE,
                    "page": page,
                    "filter": "withbody",
                },
                sleep=1.2,
            )
            if "error_message" in payload:
                print("[%s] 接口报错: %s" % (tag, payload["error_message"]))
                break
            items = payload.get("items", [])
            if not items:
                break
            for it in items:
                qid = it["question_id"]
                if qid in seen:
                    continue
                seen.add(qid)
                rows.append({
                    "source": "stackexchange",
                    "tag": tag,
                    "question_id": qid,
                    "title": it.get("title") or "",
                    "body": it.get("body") or "",
                    "tags": it.get("tags", []),
                    "score": it.get("score", 0),
                    "view_count": it.get("view_count", 0),
                    "answer_count": it.get("answer_count", 0),
                    "is_answered": it.get("is_answered", False),
                    "accepted_answer_id": it.get("accepted_answer_id"),
                    "creation_date": datetime.datetime.utcfromtimestamp(it["creation_date"]).isoformat() + "Z",
                    "link": it.get("link"),
                })
            print("[%s] page %d 累计 %d 条, quota_remaining=%s"
                  % (tag, page, len(rows), payload.get("quota_remaining")))
            if not payload.get("has_more", False):
                break
    write_jsonl(OUT, rows)


if __name__ == "__main__":
    main()
