"""
Train & Evaluate Department and Subcategory Classifiers for SmartGrievance AI.
Uses GroupShuffleSplit on template_group_id to prevent template/duplicate leakage.
Benchmarks Logistic Regression vs Linear SVM (calibrated) using Macro-F1.
"""
import json
import time
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

import sys
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "backend"))
from app.ml.language_detector import detect_language

DATA_PATH = BASE_DIR / "data" / "processed" / "grievances_clean.csv"
MODELS_DIR = BASE_DIR / "models"
REPORTS_DIR = BASE_DIR / "reports"
MODELS_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def build_feature_union():
    return FeatureUnion([
        ("word_tfidf", TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=12000,
            sublinear_tf=True,
            strip_accents="unicode",
        )),
        ("char_tfidf", TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(3, 5),
            max_features=15000,
            sublinear_tf=True,
        )),
    ])


def main():
    df = pd.read_csv(DATA_PATH)
    df["text"] = df["title"].fillna("") + " " + df["description"].fillna("")

    # Group-held-out split: 70% train, 15% val, 15% test
    gss1 = GroupShuffleSplit(n_splits=1, test_size=0.30, random_state=42)
    train_idx, temp_idx = next(gss1.split(df, df["department"], groups=df["template_group_id"]))
    train_df = df.iloc[train_idx].reset_index(drop=True)
    temp_df = df.iloc[temp_idx].reset_index(drop=True)

    gss2 = GroupShuffleSplit(n_splits=1, test_size=0.50, random_state=42)
    val_idx, test_idx = next(gss2.split(temp_df, temp_df["department"], groups=temp_df["template_group_id"]))
    val_df = temp_df.iloc[val_idx].reset_index(drop=True)
    test_df = temp_df.iloc[test_idx].reset_index(drop=True)

    print(f"Split sizes -> Train: {len(train_df)}, Val: {len(val_df)}, Test: {len(test_df)}")

    candidates = {
        "LogisticRegression": Pipeline([
            ("features", build_feature_union()),
            ("clf", LogisticRegression(C=2.0, max_iter=1000, class_weight="balanced", random_state=42)),
        ]),
        "LinearSVM": Pipeline([
            ("features", build_feature_union()),
            ("clf", CalibratedClassifierCV(LinearSVC(C=1.0, class_weight="balanced", random_state=42), cv=3)),
        ]),
    }

    val_results = {}
    best_name = None
    best_f1 = -1.0
    best_model = None

    for name, pipe in candidates.items():
        pipe.fit(train_df["text"], train_df["department"])
        preds = pipe.predict(val_df["text"])
        macro_f1 = f1_score(val_df["department"], preds, average="macro", zero_division=0)
        acc = accuracy_score(val_df["department"], preds)
        val_results[name] = {"val_accuracy": round(float(acc), 4), "val_macro_f1": round(float(macro_f1), 4)}
        print(f"Validation [{name}] -> Accuracy: {acc:.4f}, Macro-F1: {macro_f1:.4f}")
        if macro_f1 > best_f1:
            best_f1 = macro_f1
            best_name = name
            best_model = pipe

    print(f"\nSelected Best Model: {best_name} (Val Macro-F1: {best_f1:.4f})")

    # Evaluate on held-out test set
    t0 = time.perf_counter()
    test_preds = best_model.predict(test_df["text"])
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    avg_ms = elapsed_ms / max(len(test_df), 1)

    labels = sorted(df["department"].unique().tolist())
    test_acc = accuracy_score(test_df["department"], test_preds)
    test_prec = precision_score(test_df["department"], test_preds, average="macro", zero_division=0)
    test_rec = recall_score(test_df["department"], test_preds, average="macro", zero_division=0)
    test_f1 = f1_score(test_df["department"], test_preds, average="macro", zero_division=0)
    cls_rep = classification_report(test_df["department"], test_preds, labels=labels, output_dict=True, zero_division=0)
    cm = confusion_matrix(test_df["department"], test_preds, labels=labels).tolist()

    # Language detection evaluation on test set
    lang_preds = [detect_language(t)["language"] for t in test_df["text"]]
    lang_true = test_df["language"].tolist()
    lang_acc = accuracy_score(lang_true, lang_preds)
    lang_f1 = f1_score(lang_true, lang_preds, average="macro", zero_division=0)

    # Train subcategory classifier
    subcat_pipe = Pipeline([
        ("features", build_feature_union()),
        ("clf", LogisticRegression(C=2.0, max_iter=1000, class_weight="balanced", random_state=42)),
    ])
    subcat_pipe.fit(train_df["text"], train_df["subcategory"])
    subcat_acc = accuracy_score(test_df["subcategory"], subcat_pipe.predict(test_df["text"]))

    # Save models
    joblib.dump(best_model, MODELS_DIR / "department_classifier.joblib")
    joblib.dump(subcat_pipe, MODELS_DIR / "subcategory_classifier.joblib")

    report = {
        "data_source": "synthetic_grievances.csv",
        "is_synthetic": True,
        "split_method": "GroupShuffleSplit on template_group_id (70/15/15)",
        "split_sizes": {"train": len(train_df), "val": len(val_df), "test": len(test_df)},
        "validation_benchmark": val_results,
        "selected_model": best_name,
        "test_metrics": {
            "accuracy": round(float(test_acc), 4),
            "precision_macro": round(float(test_prec), 4),
            "recall_macro": round(float(test_rec), 4),
            "macro_f1": round(float(test_f1), 4),
            "subcategory_accuracy": round(float(subcat_acc), 4),
            "avg_inference_ms": round(float(avg_ms), 4),
        },
        "department_f1": {
            lbl: round(float(cls_rep[lbl]["f1-score"]), 4) for lbl in labels if lbl in cls_rep
        },
        "confusion_matrix": {"labels": labels, "matrix": cm},
        "language_detection_metrics": {
            "accuracy": round(float(lang_acc), 4),
            "macro_f1": round(float(lang_f1), 4),
        },
    }

    with open(REPORTS_DIR / "classification_evaluation.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(f"Test Accuracy: {test_acc:.4f}, Macro-F1: {test_f1:.4f}, Avg Inference: {avg_ms:.3f} ms/complaint")
    print(f"Saved models to {MODELS_DIR} and report to {REPORTS_DIR / 'classification_evaluation.json'}")


if __name__ == "__main__":
    main()
