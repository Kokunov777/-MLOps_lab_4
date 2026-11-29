"""Назначение alias champion версии Model Registry (без переобучения)."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import mlflow
from mlflow import MlflowClient

from common import MODEL_NAME, ROOT


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--version", required=True, help="Номер версии Model Registry")
    p.add_argument("--alias", default="champion")
    a = p.parse_args()
    mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000"))
    client = MlflowClient()
    version = client.get_model_version(MODEL_NAME, a.version)
    client.set_registered_model_alias(MODEL_NAME, a.alias, a.version)

    result = {
        "model": MODEL_NAME, "alias": a.alias, "version": str(a.version),
        "run_id": version.run_id, "model_uri": f"models:/{MODEL_NAME}@{a.alias}",
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    log_dir = ROOT / "logs"
    log_dir.mkdir(exist_ok=True)
    (log_dir / "registry_alias_history.jsonl").open("a", encoding="utf-8").write(
        json.dumps(result, ensure_ascii=False) + "\n"
    )


if __name__ == "__main__":
    main()
