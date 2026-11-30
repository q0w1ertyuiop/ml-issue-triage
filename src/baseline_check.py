"""预实验：检验"issue 文本能否预测问题类型"，为开题可行性提供依据。

两个实验:
  A. 时间划分内测试：用较早的 issue 训练，用最近的 issue 测试；
  B. 跨仓库迁移：用两个仓库训练，在第三个仓库上测试。
"""
import json
import os

import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PROC = os.path.join(BASE, "data", "processed")


def make_models():
    return {
        "多数类基线": DummyClassifier(strategy="most_frequent"),
        "词袋+逻辑回归": Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=3, sublinear_tf=True,
                                      stop_words="english", max_features=60000)),
            ("clf", LogisticRegression(max_iter=1000, C=4.0, class_weight="balanced")),
        ]),
        "词袋+线性SVM": Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=3, sublinear_tf=True,
                                      stop_words="english", max_features=60000)),
            ("clf", LinearSVC(C=1.0, class_weight="balanced")),
        ]),
    }


def evaluate(name, train, test, result):
    x_tr, y_tr = train["text"], train["type"]
    x_te, y_te = test["text"], test["type"]
    entry = {"split": name, "train": int(len(train)), "test": int(len(test)),
             "test_dist": {k: int(v) for k, v in y_te.value_counts().items()}, "models": {}}
    for model_name, model in make_models().items():
        model.fit(x_tr, y_tr)
        pred = model.predict(x_te)
        entry["models"][model_name] = {
            "accuracy": round(float(accuracy_score(y_te, pred)), 4),
            "macro_f1": round(float(f1_score(y_te, pred, average="macro")), 4),
        }
        print("%-14s | %-16s acc=%.4f macroF1=%.4f" % (
            name, model_name, entry["models"][model_name]["accuracy"], entry["models"][model_name]["macro_f1"]))
    result.append(entry)


def main():
    df = pd.read_csv(os.path.join(PROC, "github_issues.csv"))
    df = df[df["type"].notna() & (df["text_len"] >= 40)].copy()
    df["created_at"] = pd.to_datetime(df["created_at"], errors="coerce")
    df = df.drop_duplicates(subset=["text"])

    result = []
    cutoff = pd.Timestamp("2026-01-01", tz="UTC")
    train, test = df[df["created_at"] < cutoff], df[df["created_at"] >= cutoff]
    evaluate("时间划分(2026前->2026后)", train, test, result)

    for held_out in ["matplotlib/matplotlib", "scikit-learn/scikit-learn"]:
        tr = df[df["repo"] != held_out]
        te = df[df["repo"] == held_out]
        evaluate("跨仓库(留出%s)" % held_out.split("/")[1], tr, te, result)

    with open(os.path.join(PROC, "baseline_check.json"), "w", encoding="utf-8") as f:
        json.dump({"labeled_rows": int(len(df)), "results": result}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
