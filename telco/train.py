"""Run with python -m telco.train from the repository root."""
import hashlib
import json
import platform
from importlib.metadata import version

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier

from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, confusion_matrix,
                             f1_score, fbeta_score, precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler
from threadpoolctl import threadpool_limits

from .schema import ADDONS, CATEGORIES, DATA, FEATURES, HASH, MODEL, NUMERIC, RESULTS, SEED, clean_features

MIN_PRECISION = 0.45


def pipeline(estimator):
    prep = ColumnTransformer([
        ("numeric", StandardScaler(), NUMERIC),
        ("categories", OneHotEncoder(handle_unknown="ignore"), list(CATEGORIES)),
    ])
    return Pipeline([("clean", FunctionTransformer(clean_features)), ("prepare", prep), ("model", estimator)])


def metrics(y, score, cutoff):
    flag = score >= cutoff
    tn, fp, fn, tp = confusion_matrix(y, flag, labels=[0, 1]).ravel().tolist()
    return dict(threshold=float(cutoff), accuracy=accuracy_score(y, flag),
                precision=precision_score(y, flag, zero_division=0), recall=recall_score(y, flag),
                f1=f1_score(y, flag), f2=fbeta_score(y, flag, beta=2),
                ap=average_precision_score(y, score), roc_auc=roc_auc_score(y, score),
                tn=tn, fp=fp, fn=fn, tp=tp, alerts=tp + fp)


def select_threshold(y, score):
    candidates = pd.DataFrame([metrics(y, score, t / 100) for t in range(1, 100)])
    eligible = candidates.query("precision >= @MIN_PRECISION")
    if eligible.empty:
        raise ValueError("Validation không có ngưỡng đạt yêu cầu precision.")
    return eligible.sort_values(["f2", "precision", "threshold"], ascending=False).iloc[0].threshold


def split_ids(frame):
    # No repeated subjects in this source. Keep the holdout sealed during both searches.
    dev, test = train_test_split(frame.index, test_size=.2, stratify=frame.Churn, random_state=SEED)
    train, valid = train_test_split(dev, test_size=.25, stratify=frame.loc[dev, "Churn"], random_state=SEED)
    return {"train": train, "validation": valid, "test": test}


def audit(frame):
    stripped = frame.apply(lambda col: col.astype("string").str.strip().replace("", pd.NA))
    pd.DataFrame({"column": frame.columns, "loaded_type": frame.dtypes.astype(str).values,
                  "missing": stripped.isna().sum().values,
                  "missing_pct": stripped.isna().mean().values * 100,
                  "distinct": stripped.nunique().values}).to_csv(RESULTS / "data_profile.csv", index=False)
    if frame.customerID.isna().any() or not frame.customerID.is_unique or set(frame.Churn) != {"Yes", "No"}:
        raise ValueError("Kiểm tra lại định danh và nhãn trước khi chia tập.")
    clean = clean_features(frame)
    for col in NUMERIC:
        if clean[col].lt(0).any():
            raise ValueError(f"Cước hoặc thời gian âm trong {col}")
    return {"rows": len(frame), "columns": len(frame.columns), "duplicates": int(frame.duplicated().sum()),
            "duplicate_ids": int(frame.customerID.duplicated().sum()), "positive": int(frame.Churn.eq("Yes").sum()),
            "blank_total": int(stripped.TotalCharges.isna().sum()),
            "blank_at_zero": int((stripped.TotalCharges.isna() & frame.tenure.eq(0)).sum())}


def main():
    if hashlib.sha256(DATA.read_bytes()).hexdigest() != HASH:
        raise ValueError("CSV khác bản IBM đã kiểm chứng. Kiểm tra SHA-256 trong README.")
    RESULTS.mkdir(exist_ok=True)
    MODEL.parent.mkdir(exist_ok=True)
    df = pd.read_csv(DATA)
    summary = {"data": audit(df), "seed": SEED, "source_sha256": HASH,
               "versions": {p: version(p) for p in ("scikit-learn", "numpy", "pandas", "scipy", "joblib", "streamlit")},
               "python": platform.python_version(), "cv": {}, "test": {}, "split": {}}
    parts = split_ids(df)
    y = df.Churn.eq("Yes").astype(int)
    x = df[FEATURES]
    for name, ids in parts.items():
        summary["split"][name] = {"n": len(ids), "yes": int(y.loc[ids].sum())}
    tr, val, te = (parts[k] for k in ("train", "validation", "test"))
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    trials = {
        "Baseline": (DummyClassifier(strategy="prior"), {}),
        "Logistic Regression": (LogisticRegression(max_iter=1500, solver="lbfgs", random_state=SEED),
                                {"model__C": [.01, .1, 1, 10]}),
        "Random Forest": (RandomForestClassifier(n_estimators=140, n_jobs=1, random_state=SEED),
                          {"model__max_depth": [6, 12, None], "model__min_samples_leaf": [2, 8]}),
    }
    estimators, thresholds, validations, grid = {}, {}, {}, []
    for name, (estimator, params) in trials.items():
        search = GridSearchCV(pipeline(estimator), params, cv=folds, scoring="average_precision",
                              error_score="raise", n_jobs=1)
        search.fit(x.loc[tr], y.loc[tr])
        best = search.best_estimator_
        for _, row in pd.DataFrame(search.cv_results_).iterrows():
            grid.append({"model": name, "params": json.dumps(row.params), "ap_mean": row.mean_test_score,
                         "ap_sd": row.std_test_score, **{f"fold_{i+1}": row[f"split{i}_test_score"] for i in range(5)}})
        summary["cv"][name] = {"ap": search.best_score_, "sd": search.cv_results_["std_test_score"][search.best_index_],
                               "params": search.best_params_}
        estimators[name] = best
        prob = best.predict_proba(x.loc[val])[:, 1]
        thresholds[name] = .5 if name == "Baseline" else select_threshold(y.loc[val], prob)
        validations[name] = prob
    winner = max((n for n in trials if n != "Baseline"), key=lambda n: summary["cv"][n]["ap"])
    best = estimators[winner]
    summary.update(winner=winner, threshold=thresholds[winner], min_precision=MIN_PRECISION,
                   validation={k: metrics(y.loc[val], v, thresholds[k]) for k, v in validations.items()})
    pd.DataFrame(grid).to_csv(RESULTS / "cv.csv", index=False)
    pd.DataFrame({"y": y.loc[val], "score": validations[winner]}).to_csv(RESULTS / "validation.csv", index=False)
    for name, model in estimators.items():
        prob = model.predict_proba(x.loc[te])[:, 1]
        summary["test"][name] = metrics(y.loc[te], prob, thresholds[name])
    prob = best.predict_proba(x.loc[te])[:, 1]
    summary["default_test"] = metrics(y.loc[te], prob, .5)
    out = df.loc[te, ["customerID", *FEATURES, "Churn"]].copy()
    out["score"] = prob
    out["flag"] = prob >= thresholds[winner]
    out["outcome"] = np.select([out.flag & y.loc[te].eq(1), out.flag, y.loc[te].eq(1)], ["TP", "FP", "FN"], default="TN")
    out.to_csv(RESULTS / "holdout.csv", index=False)
    # Permute dependent services jointly to preserve valid subscriber profiles.
    groups = {"Internet + 6 dịch vụ": ["InternetService", *ADDONS],
              "Điện thoại + số đường dây": ["PhoneService", "MultipleLines"]}
    grouped = {col for cols in groups.values() for col in cols}
    groups.update({name: [name] for name in FEATURES if name not in grouped})
    rng = np.random.default_rng(SEED)
    base_ap = average_precision_score(y.loc[te], prob)
    rows = []
    for label, cols in groups.items():
        drops = []
        for _ in range(8):
            mixed = x.loc[te].copy()
            mixed[cols] = mixed[cols].iloc[rng.permutation(len(te))].to_numpy()
            # Permuting tenure and total separately could break the blank-at-zero rule.
            # Normalize genuine zero-month blanks before permuting either numeric column.
            if cols in (["tenure"], ["TotalCharges"]):
                mixed["TotalCharges"] = pd.to_numeric(mixed.TotalCharges, errors="coerce").fillna(0)
            perm_prob = best.predict_proba(mixed)[:, 1]
            drops.append(base_ap - average_precision_score(y.loc[te], perm_prob))
        rows.append({"feature": label, "ap_drop": np.mean(drops), "sd": np.std(drops)})
    pd.DataFrame(rows).sort_values("ap_drop", ascending=False).to_csv(RESULTS / "importance.csv", index=False)
    joblib.dump({"pipeline": best, "threshold": thresholds[winner], "name": winner}, MODEL, compress=3)
    np.testing.assert_array_equal(joblib.load(MODEL)["pipeline"].predict_proba(x.loc[te])[:, 1], prob)
    from .eda import make_figures
    summary["eda"] = make_figures(df.loc[tr].copy())
    (RESULTS / "metrics.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("winner", "threshold", "split", "test")}, indent=2))


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        main()

