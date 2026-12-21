# -*- coding: utf-8 -*-
"""
05_finalize.py
--------------
指南二 · 第 6、7 步：
  - 选定 C2_typed_only 作为主建模数据集（5 类单标签，监督信号明确）
  - 按时间切分 train/val/test（6:2:2），符合 EDA-Q5 的时间趋势发现
  - 输出：
      data/processed/final/train.csv, val.csv, test.csv
      data/processed/final/fields.csv       字段说明
      data/processed/final/split_record.csv   划分记录
"""
import os
import pandas as pd

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PROC = os.path.join(BASE, "data", "processed")
FINAL = os.path.join(PROC, "final")
os.makedirs(FINAL, exist_ok=True)


def main():
    df = pd.read_csv(os.path.join(PROC, "C2_typed_only.csv"),
                     parse_dates=["created_at", "updated_at"])
    df = df.sort_values("created_at").reset_index(drop=True)

    n = len(df)
    n_train = int(n * 0.6)
    n_val = int(n * 0.2)
    train = df.iloc[:n_train]
    val = df.iloc[n_train:n_train + n_val]
    test = df.iloc[n_train + n_val:]

    train.to_csv(os.path.join(FINAL, "train.csv"), index=False, encoding="utf-8")
    val.to_csv(os.path.join(FINAL, "val.csv"), index=False, encoding="utf-8")
    test.to_csv(os.path.join(FINAL, "test.csv"), index=False, encoding="utf-8")

    # 字段说明
    fields = pd.DataFrame([
        ("repo", "str", "所属仓库，如 pandas-dev/pandas"),
        ("number", "int", "GitHub issue 编号（与 repo 联合主键）"),
        ("title", "str", "issue 标题，短文本特征"),
        ("body", "str", "issue 正文，缺失已填 (no body)"),
        ("labels_list", "list", "原始 label 列表"),
        ("n_labels", "int", "label 数量"),
        ("state", "str", "open / closed"),
        ("comments", "int", "评论数（活跃度特征）"),
        ("created_at", "datetime", "创建时间，用于时间切分"),
        ("updated_at", "datetime", "最近更新时间"),
        ("keyword", "str", "映射到 stackexchange tag / hackernews query 的关键词"),
        ("month", "str", "created_at 的年月，用于 join 跨源热度"),
        ("so_n_questions", "int", "同月同关键词在 StackExchange 的提问数"),
        ("so_total_answers", "int", "同月 StackExchange 总回答数"),
        ("so_total_views", "int", "同月 StackExchange 总浏览数"),
        ("hn_n_stories", "int", "同月同关键词在 HackerNews 的故事数"),
        ("hn_total_points", "int", "同月 HackerNews 总 points"),
        ("hn_total_comments", "int", "同月 HackerNews 总评论数"),
        ("type", "str", "【目标变量】bug / performance / docs / feature / maintenance"),
    ], columns=["field", "dtype", "description"])
    fields.to_csv(os.path.join(FINAL, "fields.csv"), index=False, encoding="utf-8")

    # 划分记录
    split = pd.DataFrame([
        ("train", len(train), str(train["created_at"].min())[:10], str(train["created_at"].max())[:10],
         train["type"].value_counts().to_dict()),
        ("val",   len(val),   str(val["created_at"].min())[:10],   str(val["created_at"].max())[:10],
         val["type"].value_counts().to_dict()),
        ("test",  len(test),  str(test["created_at"].min())[:10],  str(test["created_at"].max())[:10],
         test["type"].value_counts().to_dict()),
    ], columns=["split", "rows", "start", "end", "type_dist"])
    split.to_csv(os.path.join(FINAL, "split_record.csv"), index=False, encoding="utf-8")
    print(split.to_string(index=False))


if __name__ == "__main__":
    main()
