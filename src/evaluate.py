"""Финальная оценка экспортированной модели на независимом test."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mlflow.sklearn
from sklearn.metrics import (
    ConfusionMatrixDisplay, accuracy_score, classification_report, f1_score,
)

from common import CLASS_NAMES, ROOT, load_data


def main():
    model_dir = ROOT / "exported_model"
    model = mlflow.sklearn.load_model(str(model_dir))
    X_train, X_val, X_test, y_train, y_val, y_test, dev = load_data()
    pred = model.predict(X_test)
    result = {
        "test_accuracy": accuracy_score(y_test, pred),
        "test_f1_macro": f1_score(y_test, pred, average="macro"),
        "test_f1_positive": f1_score(y_test, pred, pos_label=1),
        "n_test": int(len(X_test)),
        "classification_report": classification_report(
            y_test, pred, target_names=CLASS_NAMES, output_dict=True, zero_division=0
        ),
        "model_version": json.loads((model_dir / "metadata.json").read_text(encoding="utf-8"))["version"],
    }
    (ROOT / "test_metrics.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    fig, ax = plt.subplots(figsize=(5.4, 4.6))
    ConfusionMatrixDisplay.from_predictions(
        y_test, pred, display_labels=CLASS_NAMES, ax=ax, cmap="Blues", colorbar=False
    )
    ax.set_title("Test confusion matrix (exported model)")
    fig.savefig(ROOT / "test_confusion_matrix.png", dpi=130, bbox_inches="tight")
    plt.close(fig)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
