"""Общие функции варианта 11: загрузка Adult, разбиение и preprocessing.

Важно: все преобразования ('?' -> пропуск, импутация, OneHotEncoder) живут
внутри sklearn Pipeline и обучаются только на train. Никаких глобальных
преобразований до разбиения нет.
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

# Windows console encoding fix (MLflow may print non-ASCII characters).
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(errors="backslashreplace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(errors="backslashreplace")

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "raw"
TRAIN_FILE = DATA_DIR / "adult.data"
TEST_FILE = DATA_DIR / "adult.test"
NAMES_FILE = DATA_DIR / "adult.names"

SOURCE_URL = "https://archive.ics.uci.edu/dataset/2/adult"
MODEL_NAME = "adult-income-classifier"
EXPERIMENT_NAME = "lab4-adult-income"
SEED = 42

FEATURES = [
    "age", "workclass", "fnlwgt", "education", "education-num",
    "marital-status", "occupation", "relationship", "race", "sex",
    "capital-gain", "capital-loss", "hours-per-week", "native-country",
]
NUMERIC_FEATURES = [
    "age", "fnlwgt", "education-num", "capital-gain", "capital-loss", "hours-per-week",
]
CATEGORICAL_FEATURES = [
    "workclass", "education", "marital-status", "occupation",
    "relationship", "race", "sex", "native-country",
]
TARGET = "income"
CLASS_NAMES = ["<=50K", ">50K"]
MISSING_MARKER = "?"


def _read_original(path: Path, skip_first_line: bool = False) -> pd.DataFrame:
    """Читает оригинальный файл UCI Adult без заголовка.

    В adult.test первая строка служебная ('|1x3 Cross validator'), поэтому
    она пропускается. Пробелы после запятой убираются skipinitialspace.
    '?' превращается в NaN еще при чтении; метки '>50K.' нормализуются.
    """
    frame = pd.read_csv(
        path,
        header=None,
        names=FEATURES + ["income_raw"],
        skiprows=1 if skip_first_line else 0,
        skipinitialspace=True,
        na_values=[MISSING_MARKER],
        keep_default_na=False,
        encoding="utf-8",
    )
    for col in CATEGORICAL_FEATURES + ["income_raw"]:
        frame[col] = frame[col].astype("object").str.strip()
    for col in NUMERIC_FEATURES:
        frame[col] = pd.to_numeric(frame[col], errors="coerce")

    raw_labels = frame["income_raw"].str.rstrip(".")
    unknown = set(raw_labels.dropna().unique()) - set(CLASS_NAMES)
    if unknown:
        raise ValueError(f"Неизвестные метки целевой переменной: {sorted(unknown)}")
    frame[TARGET] = raw_labels.map({name: i for i, name in enumerate(CLASS_NAMES)}).astype("int64")
    if frame[TARGET].isna().any():
        raise ValueError("В данных есть объекты без метки")
    return frame[FEATURES + [TARGET]]


def dataset_sha256() -> str:
    """Отпечаток исходных файлов: проверка того, что данные не изменились."""
    digest = hashlib.sha256()
    for path in (TRAIN_FILE, TEST_FILE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def load_data():
    """Возвращает (X_train, X_val, X_test, y_train, y_val, y_test, dev_frame).

    train/validation получаются стратифицированным разбиением adult.data
    (80/20, seed=42). Финальный test — независимый официальный adult.test
    (16281 строка), который не участвует ни в обучении, ни в выборе модели.
    """
    dev = _read_original(TRAIN_FILE)
    test = _read_original(TEST_FILE, skip_first_line=True)
    X_dev, y_dev = dev[FEATURES], dev[TARGET]
    X_train, X_val, y_train, y_val = train_test_split(
        X_dev, y_dev, test_size=0.2, random_state=SEED, stratify=y_dev
    )
    X_test, y_test = test[FEATURES], test[TARGET]
    return X_train, X_val, X_test, y_train, y_val, y_test, dev


def make_preprocessor() -> ColumnTransformer:
    numeric = Pipeline([
        ("imputer", SimpleImputer(strategy="median", add_indicator=True)),
        ("scaler", StandardScaler()),
    ])
    categorical = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore", min_frequency=5)),
    ])
    return ColumnTransformer(
        [("num", numeric, NUMERIC_FEATURES), ("cat", categorical, CATEGORICAL_FEATURES)],
        remainder="drop",
    )


def build_model(algorithm: str, *, c: float = 1.0, trees: int = 100,
                depth: int | None = 5, min_samples_leaf: int = 1,
                class_weight: str | None = None) -> Pipeline:
    """Собирает единый Pipeline: preprocessing + классификатор."""
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.linear_model import LogisticRegression

    if algorithm == "lr":
        estimator = LogisticRegression(
            C=c, max_iter=2000, solver="lbfgs", class_weight=class_weight, random_state=SEED
        )
    elif algorithm == "rf":
        estimator = RandomForestClassifier(
            n_estimators=trees, max_depth=depth, min_samples_leaf=min_samples_leaf,
            class_weight=class_weight, random_state=SEED, n_jobs=1,
        )
    else:
        raise ValueError(f"Неизвестный алгоритм: {algorithm}")
    return Pipeline([("preprocess", make_preprocessor()), ("classifier", estimator)])


def jsonable_frame(frame: pd.DataFrame) -> list[dict]:
    """Безопасное преобразование строк DataFrame в JSON (NaN -> None)."""
    rows = []
    for record in frame.to_dict(orient="records"):
        rows.append({
            key: (None if isinstance(value, float) and np.isnan(value) else
                  value.item() if isinstance(value, np.generic) else value)
            for key, value in record.items()
        })
    return rows
