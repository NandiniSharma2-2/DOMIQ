"""Train and evaluate the character-level TF-IDF baseline."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline


RANDOM_SEED = 42
CANDIDATES = (0.1, 1.0, 10.0)


def load_split(path: Path) -> tuple[list[str], list[int]]:
    frame = pd.read_csv(path)
    return frame["normalized_domain"].astype(str).tolist(), (
        frame["label"].map({"legit": 0, "dga": 1}).astype(int).tolist()
    )


def build_pipeline(c_value: float) -> Pipeline:
    return Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    analyzer="char",
                    ngram_range=(3, 5),
                    lowercase=True,
                    sublinear_tf=True,
                    max_features=100_000,
                ),
            ),
            (
                "classifier",
                LogisticRegression(
                    C=c_value,
                    class_weight="balanced",
                    max_iter=1_000,
                    random_state=RANDOM_SEED,
                    solver="lbfgs",
                ),
            ),
        ]
    )


def metrics(y_true: list[int], y_pred: list[int], y_score: list[float]) -> dict[str, object]:
    matrix = confusion_matrix(y_true, y_pred, labels=[0, 1])
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision_macro": float(precision_score(y_true, y_pred, average="macro", zero_division=0)),
        "recall_macro": float(recall_score(y_true, y_pred, average="macro", zero_division=0)),
        "f1_macro": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, y_score)),
        "confusion_matrix": {
            "labels": ["legit", "dga"],
            "matrix": matrix.tolist(),
        },
    }


def main() -> None:
    workspace = Path(__file__).resolve().parents[3]
    processed_dir = workspace / "backend" / "data" / "processed"
    output_dir = workspace / "backend" / "models" / "baseline_tfidf"
    output_dir.mkdir(parents=True, exist_ok=True)

    train_x, train_y = load_split(processed_dir / "train.csv")
    validation_x, validation_y = load_split(processed_dir / "validation.csv")
    test_x, test_y = load_split(processed_dir / "test.csv")
    holdout_x, holdout_y = load_split(processed_dir / "holdout.csv")

    validation_runs: list[dict[str, object]] = []
    for c_value in CANDIDATES:
        model = build_pipeline(c_value)
        model.fit(train_x, train_y)
        predicted = model.predict(validation_x).tolist()
        score = model.predict_proba(validation_x)[:, 1].tolist()
        validation_metrics = metrics(validation_y, predicted, score)
        validation_runs.append(
            {
                "C": c_value,
                "metrics": validation_metrics,
            }
        )

    best_run = max(
        validation_runs,
        key=lambda item: item["metrics"]["f1_macro"],
    )
    best_c = float(best_run["C"])

    combined_x = train_x + validation_x
    combined_y = train_y + validation_y
    final_model = build_pipeline(best_c)
    final_model.fit(combined_x, combined_y)

    test_predicted = final_model.predict(test_x).tolist()
    test_score = final_model.predict_proba(test_x)[:, 1].tolist()
    holdout_predicted = final_model.predict(holdout_x).tolist()
    holdout_score = final_model.predict_proba(holdout_x)[:, 1].tolist()

    test_metrics = metrics(test_y, test_predicted, test_score)
    holdout_metrics = metrics(holdout_y, holdout_predicted, holdout_score)

    joblib.dump(final_model, output_dir / "tfidf_logistic.joblib")

    evaluation = {
        "model_type": "character-level TF-IDF + Logistic Regression",
        "positive_class": "dga",
        "negative_class": "legit",
        "random_seed": RANDOM_SEED,
        "tfidf": {
            "analyzer": "char",
            "ngram_range": [3, 5],
            "sublinear_tf": True,
            "max_features": 100_000,
        },
        "candidate_C": list(CANDIDATES),
        "validation_runs": validation_runs,
        "selected_C": best_c,
        "selection_metric": "validation macro F1",
        "test": test_metrics,
        "holdout": holdout_metrics,
    }
    with (output_dir / "evaluation.json").open("w", encoding="utf-8") as target:
        json.dump(evaluation, target, indent=2)

    print(json.dumps(evaluation, indent=2))


if __name__ == "__main__":
    main()
