"""Fixtures: um pipeline fictício com a mesma estrutura do modelo real.

Replica as 5 colunas do modelo enxuto e o mesmo pré-processamento de
ml/treino_enxuto.py (faixas de idade, Charlson 0..8, tipo x gravidade combinados
e CategoricalNB), para testar a API sem depender do `modelo_nb.joblib`.
"""

import joblib
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sklearn.compose import ColumnTransformer
from sklearn.naive_bayes import CategoricalNB
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, KBinsDiscretizer, OrdinalEncoder

from app.config import settings
from app.main import app

TIPOS = ["Emergency", "Inpatient", "Outpatient"]
GRAVIDADES = ["Mild", "Moderate", "Severe", "Critical"]


def make_fake_pipeline() -> Pipeline:
    rng = np.random.default_rng(42)
    n = 300
    X = pd.DataFrame({
        "age": rng.integers(0, 91, n),
        "baseline_charlson_comorbidity_index": rng.integers(0, 9, n),
        "encounter_type": rng.choice(np.array(TIPOS, dtype=object), n),
        "disease_severity": rng.choice(np.array(GRAVIDADES, dtype=object), n),
        "first_admission_flag": rng.integers(0, 2, n),
    })
    y = rng.integers(0, 2, n)

    tipo_x_gravidade = Pipeline([
        ("codigos", OrdinalEncoder(categories=[TIPOS, GRAVIDADES])),
        ("combina", FunctionTransformer(np.dot, kw_args={"b": np.array([[4], [1]])})),
    ])
    pre = ColumnTransformer([
        ("idade", KBinsDiscretizer(n_bins=6, encode="ordinal", strategy="quantile"), ["age"]),
        ("charlson", FunctionTransformer(np.clip, kw_args={"a_min": 0, "a_max": 8}),
         ["baseline_charlson_comorbidity_index"]),
        ("tipo_gravidade", tipo_x_gravidade, ["encounter_type", "disease_severity"]),
        ("primeira", OrdinalEncoder(categories=[[0, 1]]), ["first_admission_flag"]),
    ])
    nb = CategoricalNB(min_categories=[6, 9, 12, 2])
    return Pipeline([("pre", pre), ("nb", nb)]).fit(X, y)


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
