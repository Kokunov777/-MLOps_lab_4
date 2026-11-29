"""Экспорт champion в автономную папку exported_model.

Alias разрешается один раз, после чего сохраняется конкретная нумерованная
версия: контейнер не зависит от MLflow и от последующей смены alias.
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

import mlflow
import mlflow.sklearn
from mlflow import MlflowClient

from common import (
    CATEGORICAL_FEATURES, CLASS_NAMES, FEATURES, MODEL_NAME, NUMERIC_FEATURES,
    ROOT, SOURCE_URL, jsonable_frame, load_data, dataset_sha256,
)


def main():
    mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000"))
    client = MlflowClient()
    mv = client.get_model_version_by_alias(MODEL_NAME, "champion")
    model = mlflow.sklearn.load_model(f"models:/{MODEL_NAME}/{mv.version}")

    out = ROOT / "exported_model"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    mlflow.sklearn.save_model(
        model, str(out),
        pip_requirements=(ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines(),
    )

    X_train, X_val, X_test, y_train, y_val, y_test, dev = load_data()
    sample = X_test.head(3)
    metadata = {
        "name": MODEL_NAME,
        "version": str(mv.version),
        "run_id": mv.run_id,
        "source": SOURCE_URL,
        "dataset_sha256": dataset_sha256(),
        "features": FEATURES,
        "numeric_features": NUMERIC_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "classes": CLASS_NAMES,
        "missing_marker": "?",
        "n_test": int(len(X_test)),
    }
    (out / "metadata.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
    request = {"instances": jsonable_frame(sample)}
    (ROOT / "sample_request.json").write_text(
        json.dumps(request, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    expected = model.predict(sample).astype(int).tolist()
    (ROOT / "expected_predictions.json").write_text(json.dumps(expected), encoding="utf-8")
    print(json.dumps(metadata, indent=2, ensure_ascii=False))
    print("expected_predictions =", expected)


if __name__ == "__main__":
    main()
