"""Train and evaluate the issue classifier on the NLBSE'24 dataset.

Usage: python ml/train.py        (downloads the data on first run)

Model selection uses cross-validation on the training split only. The test
split is scored once, for the selected model (plus a majority-class baseline).
"""

import json
import sys
import time
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

import joblib
import pandas as pd
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import LeaveOneGroupOut, StratifiedKFold, cross_val_score
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import Pipeline, make_pipeline, make_union
from sklearn.svm import LinearSVC

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.ml.text import clean_text  # noqa: E402

COMMIT = "2927bc67eb42db8affd16eaf3e5a6d74f3063961"
SOURCE = f"https://raw.githubusercontent.com/nlbse2024/issue-report-classification/{COMMIT}/data"
SEED = 42


def load(split: str) -> pd.DataFrame:
    path = ROOT / "ml" / "data" / f"issues_{split}.csv"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".part")
        for attempt in range(5):
            try:
                with urllib.request.urlopen(f"{SOURCE}/{path.name}", timeout=30) as response:
                    temporary.write_bytes(response.read())
                temporary.replace(path)
                break
            except (OSError, urllib.error.URLError) as error:
                temporary.unlink(missing_ok=True)
                if attempt == 4:
                    raise RuntimeError(f"Could not download {path.name}") from error
                time.sleep(2 ** attempt)
    frame = pd.read_csv(path)
    frame["text"] = [clean_text(t, b) for t, b in zip(frame.title.fillna(""), frame.body.fillna(""))]
    return frame


def features():
    return make_union(
        TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=30000, sublinear_tf=True),
        TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=3, max_features=30000, sublinear_tf=True),
    )


def candidates() -> dict[str, Pipeline]:
    return {
        "majority_baseline": make_pipeline(features(), DummyClassifier()),
        "complement_nb": make_pipeline(features(), ComplementNB()),
        "logistic_regression": make_pipeline(features(), LogisticRegression(alpha=0.25, max_iter=3000)),
        "linear_svm": make_pipeline(features(), CalibratedClassifierCV(LinearSVC(C=0.5), cv=3)),
    }


def main() -> None:
    train, test = load("train"), load("test")
    eda = {
        "train_rows": len(train),
        "test_rows": len(test),
        "class_counts_train": train.label.value_counts().to_dict(),
        "repositories": sorted(train.repo.unique()),
        "missing_bodies_train": int(train.body.isna().sum()),
        "median_characters": int(train.text.str.len().median()),
    }
    before = len(train)
    train = train.drop_duplicates("text")
    eda["duplicate_rows_removed_train"] = before - len(train)
    before = len(test)
    test = test[~test.text.isin(set(train.text))]
    eda["test_rows_overlapping_train_removed"] = before - len(test)

    folds = StratifiedKFold(5, shuffle=True, random_state=SEED)
    cv = {}
    for name, model in candidates().items():
        scores = cross_val_score(model, train.text, train.label, cv=folds, scoring="f1_macro", n_jobs=-1)
        cv[name] = {"macro_f1_mean": round(float(scores.mean()), 4), "macro_f1_std": round(float(scores.std()), 4)}
        print(name, cv[name])

    # Select on transfer to unseen repositories, using training data only.
    group_scores = {}
    for name, candidate in candidates().items():
        scores = cross_val_score(candidate, train.text, train.label, groups=train.repo,
                                 cv=LeaveOneGroupOut(), scoring="f1_macro", n_jobs=-1)
        group_scores[name] = scores
    best = max(group_scores, key=lambda name: float(group_scores[name].mean()))
    model = candidates()[best].fit(train.text, train.label)
    predicted = model.predict(test.text)
    baseline = candidates()["majority_baseline"].fit(train.text, train.label).predict(test.text)
    labels = sorted(train.label.unique())
    report = classification_report(test.label, predicted, output_dict=True)

    # How well does it transfer to a repository it has never seen?
    everything = train
    unseen = group_scores[best]
    repo_order = sorted(everything.repo.unique())

    metrics = {
        "dataset": {"name": "NLBSE'24 issue report classification", "source": SOURCE, **eda},
        "cross_validation": cv,
        "selected_model": best,
        "selection_metric": "mean repository-held-out macro-F1",
        "repository_cv_mean": {name: round(float(scores.mean()), 4) for name, scores in group_scores.items()},
        "test": {
            "accuracy": round(float(accuracy_score(test.label, predicted)), 4),
            "macro_f1": round(float(f1_score(test.label, predicted, average="macro")), 4),
            "baseline_macro_f1": round(float(f1_score(test.label, baseline, average="macro")), 4),
            "per_class": {k: {m: round(float(v), 4) for m, v in report[k].items()} for k in labels},
            "labels": labels,
            "confusion_matrix": confusion_matrix(test.label, predicted, labels=labels).tolist(),
        },
        "unseen_repository_macro_f1": {r: round(float(s), 4) for r, s in zip(repo_order, unseen)},
        "trained_on": date.today().isoformat(),
        "sklearn_version": sklearn.__version__,
    }
    models = ROOT / "ml" / "models"
    models.mkdir(exist_ok=True)
    joblib.dump(model, models / "classifier.joblib", compress=3)
    reports = ROOT / "ml" / "reports"
    reports.mkdir(exist_ok=True)
    (reports / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
