"""Одно обучение = один run в MLflow Tracking.

Запуск из корня проекта:
  python src/train.py --algorithm lr --c 1.0
  python src/train.py --algorithm rf --trees 200 --depth 10 --register
""" 
from __future__ import annotations

import argparse
import json
import os
import platform
import sys
from pathlib import Path

# Windows console (cp1251) cannot print the emoji MLflow writes on run exit.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(errors="backslashreplace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(errors="backslashreplace")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mlflow
import mlflow.sklearn
from mlflow.data import from_pandas
from mlflow.models import infer_signature
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
)

from common import (
    CLASS_NAMES,
    DATA_DIR,
    TEST_FILE,
    TRAIN_FILE,
    EXPERIMENT_NAME,
    FEATURES,
    MODEL_NAME,
    NUMERIC_FEATURES,
    ROOT,
    SEED,
    SOURCE_URL,
    TARGET,
    build_model,
    dataset_sha256,
    load_data,
)


def parse_args():
    p = argparse.ArgumentParser(description="Adult income: training run with MLflow tracking")
    p.add_argument("--algorithm", choices=["lr", "rf"], default="lr")
    p.add_argument("--c", type=float, default=1.0, help="LogisticRegression C")
    p.add_argument("--trees", type=int, default=100, help="RandomForest n_estimators")
    p.add_argument("--depth", type=int, default=-9, help="RandomForest max_depth; 0 = None")
    p.add_argument("--min-samples-leaf", type=int, default=1)
    p.add_argument("--class-weight", choices=["none", "balanced"], default="none")
    p.add_argument("--register", action="store_true", help="Зарегистрировать модель в Registry")
    p.add_argument("--run-name", default=None)
    return p.parse_args()


def main():
    args = parse_args()
    mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000"))
    mlflow.set_experiment(EXPERIMENT_NAME)

    X_train, X_val, X_test, y_train, y_val, y_test, dev = load_data()
    depth = None if args.depth == 0 else args.depth
    class_weight = None if args.class_weight == "none" else args.class_weight
    model = build_model(
        args.algorithm, c=args.c, trees=args.trees, depth=depth,
        min_samples_leaf=args.min_samples_leaf, class_weight=class_weight,
    )

    params = {
        "algorithm": args.algorithm, "seed": SEED, "dataset": "UCI Adult (local files)",
        "features_count": len(FEATURES), "n_train": len(X_train),
        "n_validation": len(X_val), "n_test": len(X_test),
        "missing_marker": "?", "numeric_imputer": "median+indicator",
        "categorical_imputer": "most_frequent",
        "onehot_min_frequency": 5, "onehot_handle_unknown": "ignore",
        "selection_metric": "val_f1_macro",
    }
    params.update(
        {"C": args.c} if args.algorithm == "lr" else
        {"trees": args.trees, "depth": args.depth, "min_samples_leaf": args.min_samples_leaf}
    )
    params["class_weight"] = args.class_weight

    tags = {
        "dataset_sha256": dataset_sha256(),
        "purpose": "lab4",
        "variant": "11-adult-income",
        "selection_metric": "val_f1_macro",
        "os": platform.system(),
        "python": platform.python_version(),
        "registered": str(args.register).lower(),
    }

    with mlflow.start_run(run_name=args.run_name or f"{args.algorithm}-adult") as run:
        mlflow.log_params(params)
        mlflow.set_tags(tags)

        model.fit(X_train, y_train)
        pred = model.predict(X_val)
        metrics = {
            "val_accuracy": accuracy_score(y_val, pred),
            "val_f1_macro": f1_score(y_val, pred, average="macro"),
            "val_f1_positive": f1_score(y_val, pred, pos_label=1),
            "val_precision_positive": precision_score(y_val, pred, pos_label=1, zero_division=0),
            "val_recall_positive": recall_score(y_val, pred, pos_label=1, zero_division=0),
        }
        mlflow.log_metrics(metrics)

        mlflow.log_input(
            from_pandas(dev, source=SOURCE_URL, targets=TARGET),
            context="adult_data_before_split",
        )
        mlflow.log_dict({
            "source": SOURCE_URL,
            "train_file": TRAIN_FILE.name,
            "test_file": TEST_FILE.name,
            "test_note": "final holdout = official adult.test; not used for selection",
            "random_state": SEED,
            "train_indices": X_train.index.tolist(),
            "validation_indices": X_val.index.tolist(),
            "test_indices": X_test.index.tolist(),
            "features": FEATURES,
            "class_names": CLASS_NAMES,
        }, "split.json")
        mlflow.log_artifact(str(Path(__file__).resolve()), artifact_path="source")
        mlflow.log_artifact(str(ROOT / "src" / "common.py"), artifact_path="source")
        mlflow.log_artifact(str(ROOT / "requirements.txt"), artifact_path="source")

        fig, ax = plt.subplots(figsize=(5.4, 4.6))
        ConfusionMatrixDisplay.from_predictions(
            y_val, pred, display_labels=CLASS_NAMES, ax=ax, cmap="Blues", colorbar=False
        )
        ax.set_title("Validation confusion matrix")
        mlflow.log_figure(fig, "validation_confusion_matrix.png")
        plt.close(fig)

        # Пропуски в числовых колонках превращают их в float; signature должна
        # описывать именно такой вход, иначе API получит schema enforcement error.
        sample = X_train.head(100).copy()
        for column in NUMERIC_FEATURES:
            sample[column] = sample[column].astype("float64")
        example = X_train.head(3).copy()
        for column in NUMERIC_FEATURES:
            example[column] = example[column].astype("float64")
        info = mlflow.sklearn.log_model(
            model,
            name="model",
            input_example=example,
            signature=infer_signature(sample, model.predict(sample)),
            pip_requirements=(ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines(),
        )

        result = {
            "run_id": run.info.run_id,
            "run_name": args.run_name or f"{args.algorithm}-adult",
            "algorithm": args.algorithm,
            "params": params,
            "tags": tags,
            "metrics": metrics,
            "model_uri": info.model_uri,
            "registered_version": None,
        }
        if args.register:
            mv = mlflow.register_model(info.model_uri, MODEL_NAME)
            result["registered_version"] = str(mv.version)
            print(f"REGISTERED_VERSION={mv.version}")

        print(json.dumps(result, indent=2, ensure_ascii=False))
        log_dir = ROOT / "logs"
        log_dir.mkdir(exist_ok=True)
        with (log_dir / "experiment_results.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(result, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
