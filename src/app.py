"""FastAPI-сервис предсказаний для варианта 11 (Adult income).
Загружает экспортированную MLflow-модель один раз при старте.
Внутри контейнера MODEL_DIR=/app/exported_model; при локальном запуске
на Windows используется ./exported_model рядом с корнем проекта.
"""
from __future__ import annotations

import json
import logging
import math
import os
import sys
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(errors="backslashreplace")

from typing import Any

import mlflow.sklearn
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = Path(os.getenv("MODEL_DIR", "/app/exported_model"))
if not (MODEL_DIR / "MLmodel").exists():
    MODEL_DIR = ROOT / "exported_model"

model = mlflow.sklearn.load_model(str(MODEL_DIR))
meta = json.loads((MODEL_DIR / "metadata.json").read_text(encoding="utf-8"))
FEATURES = meta["features"]
NUMERIC = set(meta["numeric_features"])
REQUIRED = set(FEATURES)
CLASSES = meta["classes"]

app = FastAPI(title="Adult income classifier (variant 11)", version="1.0")
log = logging.getLogger("uvicorn.error")
log.info("model loaded from %s, registry version=%s", MODEL_DIR, meta["version"])


class PredictRequest(BaseModel):
    instances: list[dict[str, Any]] = Field(min_length=1, max_length=100)


def _to_frame(rows: list[dict[str, Any]]) -> pd.DataFrame:
    """Проверяет контракт входа: ровно все признаки, числа конечны, ? -> NaN."""
    cleaned = []
    for i, row in enumerate(rows):
        if set(row) != REQUIRED:
            raise HTTPException(
                422,
                detail={
                    "message": f"row {i}: each instance must contain exactly these features",
                    "features": FEATURES,
                    "missing": sorted(REQUIRED - set(row)),
                    "extra": sorted(set(row) - REQUIRED),
                },
            )
        item: dict[str, Any] = {}
        for col in FEATURES:
            value = row[col]
            is_missing = value is None or (
                isinstance(value, str) and value.strip() in {"", "?"}
            )
            if is_missing:
                item[col] = np.nan
            elif col in NUMERIC:
                try:
                    number = float(value)
                except (TypeError, ValueError):
                    raise HTTPException(
                        422, detail=f"row {i}: feature '{col}' must be a finite number"
                    )
                if not math.isfinite(number):
                    raise HTTPException(
                        422, detail=f"row {i}: feature '{col}' must be a finite number"
                    )
                item[col] = number
            else:
                item[col] = str(value).strip()
        cleaned.append(item)
    return pd.DataFrame(cleaned, columns=FEATURES)


@app.get("/health")
def health():
    return {"status": "ok", "model_version": meta["version"], "model": meta["name"]}


@app.get("/metadata")
def metadata():
    return meta


@app.post("/predict")
def predict(body: PredictRequest):
    start = time.perf_counter()
    X = _to_frame(body.instances)
    predictions = model.predict(X).astype(int).tolist()
    elapsed = (time.perf_counter() - start) * 1000
    log.info(
        "prediction model_version=%s rows=%s latency_ms=%.3f",
        meta["version"], len(X), elapsed,
    )
    return {
        "predictions": predictions,
        "class_names": [CLASSES[value] for value in predictions],
        "model_version": meta["version"],
        "n_instances": len(X),
        "latency_ms": round(elapsed, 3),
    }
