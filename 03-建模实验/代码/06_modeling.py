# -*- coding: utf-8 -*-
"""
指南三 · 模型训练、比较、改进与最终测试
任务:GitHub issue 五分类(bug / feature / docs / performance / maintenance)
数据:沿用指南二最终划分 data/processed/final/{train,val,test}.csv(C2_typed_only,时间切分 6:2:2)
输入:经数据探查确认,body 为统一模板占位文本(无类别区分度),主输入采用标题 title。
输出:
  reports/results/*.csv     各步骤结果
  models/final_model.joblib  入选模型
"""
import os, json, time, itertools, warnings
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.naive_bayes import MultinomialNB
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, f1_score, classification_report
warnings.filterwarnings("ignore")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "reports", "results")
MDIR = os.path.join(ROOT, "models")
os.makedirs(RES, exist_ok=True); os.makedirs(MDIR, exist_ok=True)

# ---------- 1. 读取指南二的最终划分 ----------
def load_split(col="title"):
    base = os.path.join(ROOT, "data", "processed", "final")
    tr = pd.read_csv(os.path.join(base, "train.csv")).fillna("")
    va = pd.read_csv(os.path.join(base, "val.csv")).fillna("")
    te = pd.read_csv(os.path.join(base, "test.csv")).fillna("")
    for d in (tr, va, te):
        d["text"] = d[col].astype(str).str.lower()
    return tr, va, te

train_df, val_df, test_df = load_split("title")
Xtr, ytr = train_df["text"], train_df["type"].values
Xva, yva = val_df["text"], val_df["type"].values
Xte, yte = test_df["text"], test_df["type"].values
CLASSES = sorted(set(ytr))
print("split:", len(Xtr), len(Xva), len(Xte), "classes:", CLASSES)

def make_vec(**kw):
    p = dict(max_features=20000, ngram_range=(1, 2), min_df=1,
             sublinear_tf=True, stop_words="english")
    p.update(kw)
    return TfidfVectorizer(**p)

def ev(pipe, X, y):
    pred = pipe.predict(X)
    return accuracy_score(y, pred), f1_score(y, pred, average="macro")

rows = []
def log(step, model, params, va_acc, va_f1, **extra):
    d = dict(step=step, model=model, params=str(params),
             val_acc=round(va_acc, 4), val_macroF1=round(va_f1, 4))
    d.update(extra); rows.append(d)

# ---------- 2. 参照方法 + 至少 5 种 ML 方法(默认参数) ----------
print("\n[step2] initial model comparison ...")
initial_models = {
    "majority_baseline":  DummyClassifier(strategy="most_frequent"),   # 非ML参照
    "multinomial_nb":     MultinomialNB(),
    "logistic_regression":LogisticRegression(),
    "linear_svc":        LinearSVC(),
    "decision_tree":     DecisionTreeClassifier(),
    "random_forest":     RandomForestClassifier(n_estimators=200, n_jobs=-1, random_state=42),
    "gradient_boosting": GradientBoostingClassifier(random_state=42),
}
fitted = {}
for name, clf in initial_models.items():
    t0 = time.time()
    pipe = Pipeline([("vec", make_vec()), ("clf", clf)])
    pipe.fit(Xtr, ytr)
    acc, f1 = ev(pipe, Xva, yva)
    fitted[name] = pipe
    log("2_initial", name, "default", acc, f1, train_sec=round(time.time()-t0,1))
    print(f"  {name:22s} acc={acc:.4f} macroF1={f1:.4f}")

best_name = max(rows, key=lambda r: r["val_macroF1"])["model"]
print("  best initial:", best_name)

# val 逐样本预测(供案例分析)
pred_best = fitted[best_name].predict(Xva)
pd.DataFrame({"repo": val_df["repo"].values, "number": val_df["number"].values,
              "title": val_df["title"].str[:120].values, "true": yva,
              "pred": pred_best, "correct": (yva == pred_best)}).to_csv(
    os.path.join(RES, "predictions_val.csv"), index=False)

# ---------- 3. 参数调整 ----------
print("\n[step3] parameter tuning ...")
tuning = {
    "linear_svc":         {"C": [0.1, 0.5, 1.0, 2.0], "class_weight": [None, "balanced"]},
    "logistic_regression": {"C": [0.3, 1.0, 3.0],      "class_weight": [None, "balanced"]},
}
tuned = {}
for base_model, grid in tuning.items():
    keys = list(grid.keys())
    for combo in itertools.product(*grid.values()):
        params = dict(zip(keys, combo))
        clf = LinearSVC(**params) if base_model == "linear_svc" else LogisticRegression(**params)
        pipe = Pipeline([("vec", make_vec()), ("clf", clf)])
        pipe.fit(Xtr, ytr)
        acc, f1 = ev(pipe, Xva, yva)
        log("3_tune", base_model, params, acc, f1)
        tuned[(base_model, json.dumps(params))] = (acc, f1, pipe)
        print(f"  {base_model} {params} -> acc={acc:.4f} f1={f1:.4f}")

best_key = max(tuned, key=lambda k: tuned[k][1])
best_base, best_params = best_key
best_pipe = tuned[best_key][2]
print("  best tuned:", best_base, best_params)

# ---------- 4. 数据方案调整(保持最优模型/参数,每次只调一项) ----------
print("\n[step4] data scheme comparison ...")
def eval_variant(desc, col=None, vec_kw=None, active_only=False, add_struct=False):
    tr_d, va_d = train_df, val_df
    if active_only:
        tr_d = tr_d[tr_d["comments"] >= 2]
    text_col = col or "text"
    v = make_vec(**(vec_kw or {}))
    Ztr = v.fit_transform(tr_d[text_col]); Zva = v.transform(va_d[text_col])
    if add_struct:
        from scipy.sparse import hstack
        Ztr = hstack([Ztr, tr_d[["comments","n_labels"]].fillna(0).astype(float).values])
        Zva = hstack([Zva, va_d[["comments","n_labels"]].fillna(0).astype(float).values])
    clf = type(best_pipe.named_steps["clf"])(**json.loads(best_params))
    clf.fit(Ztr, tr_d["type"].values)
    pred = clf.predict(Zva)
    acc = accuracy_score(yva, pred); f1 = f1_score(yva, pred, average="macro")
    log("4_data", best_base+"(same params)", desc, acc, f1, n_train=len(tr_d))
    print(f"  {desc}: n_train={len(tr_d)} acc={acc:.4f} f1={f1:.4f}")

eval_variant("baseline(title+tfidf1~2, 基准)")
eval_variant("text=title+body 拼接", col=None)  # placeholder, replaced below
# 修正:标题+body 拼接
tr2=train_df.copy(); va2=val_df.copy()
tr2["text2"]=(tr2["title"].str.lower()+" "+tr2["body"].str.lower()); va2["text2"]=va2["title"].str.lower()+" "+va2["body"].str.lower()
v=make_vec(); Ztr=v.fit_transform(tr2["text2"]); Zva=v.transform(va2["text2"])
clf=type(best_pipe.named_steps["clf"])(**json.loads(best_params)); clf.fit(Ztr,ytr)
pred=clf.predict(Zva); log("4_data",best_base,"title+body 拼接(对比)",accuracy_score(yva,pred),f1_score(yva,pred,average="macro"))
print("  title+body 拼接: acc=%.4f f1=%.4f"%(accuracy_score(yva,pred),f1_score(yva,pred,average="macro")))

eval_variant("仅 unigram(1,1)", vec_kw={"ngram_range":(1,1)})
eval_variant("1~3gram", vec_kw={"ngram_range":(1,3)})
eval_variant("加入结构化特征 comments+n_labels", add_struct=True)
eval_variant("仅活跃 issue(comments>=2) 重训", active_only=True)

# ---------- 5. 案例分析 ----------
print("\n[step5] case analysis ...")
pred_df = pd.read_csv(os.path.join(RES, "predictions_val.csv"))
wrong = pred_df[~pred_df["correct"]]
cases = []
for c in CLASSES:
    sub = wrong[wrong["true"] == c].head(1)
    for _, r in sub.iterrows():
        cases.append(dict(kind="错分案例", repo=r["repo"], number=r["number"],
                          true=r["true"], pred=r["pred"], title=r["title"][:90]))
ok = pred_df[pred_df["correct"] & (pred_df["true"]=="bug")].head(1)
for _, r in ok.iterrows():
    cases.append(dict(kind="正确典型", repo=r["repo"], number=r["number"],
                      true=r["true"], pred=r["pred"], title=r["title"][:90]))
pd.DataFrame(cases).to_csv(os.path.join(RES, "step5_case_analysis.csv"), index=False)
print("  cases:", len(cases))

# ---------- 6. 改进:class_weight=balanced + SVC/LR 软投票 ----------
print("\n[step6] improvement ...")
# 改进1:balanced class weight
imp_svc = Pipeline([("vec", make_vec()),
                    ("clf", LinearSVC(**{**json.loads(best_params), "class_weight":"balanced"}))])
imp_svc.fit(Xtr, ytr)
a1,f1 = ev(imp_svc, Xva, yva)
log("6_improve", "linear_svc_balanced", "class_weight=balanced", a1, f1)

# 改进2:软投票集成(线性SVC + 逻辑回归,概率平均)
# 先各自拟合并共享同一 vec
vec_ens = make_vec()
Ztr = vec_ens.fit_transform(Xtr); Zva = vec_ens.transform(Xva)
svc_raw = LinearSVC(**json.loads(best_params)); svc_raw.fit(Ztr, ytr)
lr_ens = LogisticRegression(**json.loads(best_params)); lr_ens.fit(Ztr, ytr)
# SVC 校准成概率
from sklearn.calibration import CalibratedClassifierCV
svc_cal = CalibratedClassifierCV(svc_raw, cv=3); svc_cal.fit(Ztr, ytr)
p1 = svc_cal.predict_proba(Zva); p2 = lr_ens.predict_proba(Zva)
classes = svc_cal.classes_
pred_ens = classes[np.argmax(0.5*p1+0.5*p2, axis=1)]
a2 = accuracy_score(yva, pred_ens); f2 = f1_score(yva, pred_ens, average="macro")
log("6_improve", "svc+lr_softvote", "avg prob 0.5/0.5", a2, f2)
print(f"  balanced svc: acc={a1:.4f} f1={f1:.4f} | soft vote: acc={a2:.4f} f1={f2:.4f}")

# ---------- 7. 稳定性检验:两套方案 × 3 个随机种子 ----------
print("\n[step7] stability ...")
stab=[]
for seed in [42, 7, 2026]:
    for name, mk in [
        ("linear_svc", lambda: Pipeline([("vec", make_vec()),("clf", LinearSVC(**json.loads(best_params), random_state=seed))])),
        ("random_forest", lambda: Pipeline([("vec", make_vec()),("clf", RandomForestClassifier(n_estimators=200, n_jobs=-1, random_state=seed))])),
    ]:
        p=mk(); p.fit(Xtr,ytr); a,f=ev(p,Xva,yva)
        stab.append(dict(seed=seed, model=name, val_acc=round(a,4), val_macroF1=round(f,4)))
        print(f"  seed={seed} {name}: acc={a:.4f} f1={f:.4f}")
pd.DataFrame(stab).to_csv(os.path.join(RES,"step7_stability.csv"), index=False)

# ---------- 8. 最终测试 ----------
print("\n[step8] final test ...")
final_pipe = best_pipe
pred_test = final_pipe.predict(Xte)
facc = accuracy_score(yte, pred_test); ff1 = f1_score(yte, pred_test, average="macro")
rep = classification_report(yte, pred_test, output_dict=True)
log("8_final_test", best_base+" (tuned)", best_params, facc, ff1, test_acc=round(facc,4), test_macroF1=round(ff1,4))
print(f"  FINAL TEST acc={facc:.4f} macroF1={ff1:.4f}")
print(classification_report(yte, pred_test))
pd.DataFrame(rep).T.to_csv(os.path.join(RES,"step8_class_report.csv"))

# ---------- 9. 保存模型 ----------
import joblib
joblib.dump({"pipeline": final_pipe, "classes": list(CLASSES),
             "config": {"model": best_base, "params": best_params,
                        "input": "title", "data": "C2_typed_only time-split 6:2:2"}},
            os.path.join(MDIR, "final_model.joblib"))
print("  model saved -> models/final_model.joblib")

pd.DataFrame(rows).to_csv(os.path.join(RES,"all_results.csv"), index=False)
print("\nDONE.")
