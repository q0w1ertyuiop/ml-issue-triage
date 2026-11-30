"""采集脚本共用的 HTTP 工具：带重试、退避与统一 UA 的 JSON 请求。"""
import json
import os
import time

import requests

UA = "ml-course-project/1.0 (student research; contact: course-project@example.edu)"
TIMEOUT = 30
MAX_RETRY = 4


class FetchError(RuntimeError):
    pass


def _headers():
    h = {"User-Agent": UA, "Accept": "application/json"}
    token = os.environ.get("GITHUB_TOKEN")
    return h, token


def fetch_json(url, params=None, headers=None, sleep=1.0):
    """GET 一个 JSON 接口，遇到 5xx / 429 / 网络错误时指数退避重试。"""
    h, token = _headers()
    if headers:
        h.update(headers)
    last_err = None
    for attempt in range(MAX_RETRY):
        try:
            resp = requests.get(url, params=params, headers=h, timeout=TIMEOUT)
            if resp.status_code in (403, 429) and "rate limit" in resp.text.lower():
                wait = int(resp.headers.get("Retry-After", 60))
                print("  [rate-limit] 等待 %ss 后重试 %s" % (wait, url))
                time.sleep(wait)
                last_err = FetchError("rate limited: %s" % resp.status_code)
                continue
            resp.raise_for_status()
            time.sleep(sleep)
            return resp.json()
        except Exception as exc:  # noqa: BLE001 - 采集脚本需要兜底重试
            last_err = exc
            wait = 2 ** attempt
            print("  [retry %d/%d] %s (%s)" % (attempt + 1, MAX_RETRY, exc, url))
            time.sleep(wait)
    raise FetchError("请求失败: %s ; 最后一次错误: %s" % (url, last_err))


def write_jsonl(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print("已写入 %d 条 -> %s" % (len(rows), path))


def read_jsonl(path):
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]
