"""Fixtures: um pipeline fictício com a mesma estrutura do modelo real.

Replica as 5 colunas do modelo enxuto e o mesmo `ColumnTransformer`, para testar
a API sem depender do `modelo_nb.joblib`.
"""

import joblib
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.naive_bayes import GaussianNB
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from app.config import settings
from app.main import app

NUMERIC = ["age", "baseline_charlson_comorbidity_index"]

CATEGORICAL = {
    "encounter_type": ["Emergency", "Inpatient", "Outpatient"],
    "disease_severity": ["Mild", "Moderate", "Severe", "Critical"],
    "first_admission_flag": [0, 1],
}


def make_fake_pipeline() -> Pipeline:
    rng = np.random.default_rng(42)
    n = 300
    X = pd.DataFrame({c: rng.normal(50, 10, n) for c in NUMERIC})
    for col, values in CATEGORICAL.items():
        X[col] = rng.choice(np.array(values, dtype=object), n)
    y = rng.integers(0, 2, n)

    pre = ColumnTransformer(
        [
            ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), NUMERIC),
            (
                "cat",
                Pipeline([
                    ("imp", SimpleImputer(strategy="most_frequent")),
                    ("enc", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
                ]),
                list(CATEGORICAL),
            ),
        ],
        remainder="drop",
        verbose_feature_names_out=False,
    )  # fmt: skip
    return Pipeline([("preprocessor", pre), ("classifier", GaussianNB())]).fit(X, y)


@pytest.fixture(scope="session")
def fake_model_path(tmp_path_factory):
    path = tmp_path_factory.mktemp("model") / "modelo_nb.joblib"
    joblib.dump(make_fake_pipeline(), path)
    return path


@pytest.fixture
def client(fake_model_path, monkeypatch):
    monkeypatch.setattr(settings, "model_path", fake_model_path)
    with TestClient(app) as c:
        yield c


@pytest.fixture
def client_without_model(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "model_path", tmp_path / "inexistente.joblib")
    with TestClient(app) as c:
        yield c


@pytest.fixture
def payload() -> dict:
    """Exemplo de entrada do formulário enxuto (campos amigáveis)."""
    return {
        "age": 72,
        "charlson_comorbidity_index": 3,
        "encounter_type": "Emergency",
        "disease_severity": "Moderate",
        "is_first_admission": False,
    }
