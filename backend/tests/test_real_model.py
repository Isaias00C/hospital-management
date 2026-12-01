"""Protege a integração com o artefato versionado, além do pipeline fictício."""

from pathlib import Path

import joblib
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import ml
from app.config import settings
from app.main import app


REAL_MODEL = Path(__file__).resolve().parents[1] / "model" / "modelo_nb.joblib"


def test_real_artifact_prediction(monkeypatch, payload):
    monkeypatch.setattr(settings, "model_path", REAL_MODEL)
    with TestClient(app) as client:
        assert client.get("/ready").status_code == 200
        response = client.post("/api/v1/predict/readmission-30d", json=payload)
    assert response.status_code == 200
    result = response.json()
    assert result["predicted_class"] in (0, 1)
    assert sum(result["probabilities"].values()) == pytest.approx(1.0, abs=1e-3)
    assert "30 dias" in result["recommendation"]


def test_rejects_artifact_with_other_columns(fake_model_path, tmp_path):
    other = joblib.load(fake_model_path)
    other.named_steps["preprocessor"].feature_names_in_ = np.array([*ml.MODEL_COLUMNS, "gender"])
    path = tmp_path / "wrong.joblib"
    joblib.dump(other, path)
    with pytest.raises(ValueError, match="Artefato incompatível"):
        ml.load_model(path)
