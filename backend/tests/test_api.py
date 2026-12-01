import pytest

from app import ml
from app.schemas import ReadmissionRequest

URL = "/api/v1/predict/readmission-30d"


# ---------- endpoints ----------


def test_health_ok(client):
    body = client.get("/health").json()
    assert body["status"] == "ok"
    assert body["model_loaded"] is True


def test_health_degraded_without_model(client_without_model):
    body = client_without_model.get("/health").json()
    assert body["status"] == "degraded"
    assert body["model_loaded"] is False


def test_readiness_ok(client):
    ready = client.get("/ready")
    assert ready.status_code == 200
    assert ready.json()["model_loaded"] is True


def test_readiness_unavailable_without_model(client_without_model):
    unavailable = client_without_model.get("/ready")
    assert unavailable.status_code == 503
    assert unavailable.json()["model_loaded"] is False


def test_predict_ok(client, payload):
    res = client.post(URL, json=payload)
    assert res.status_code == 200
    body = res.json()
    assert body["predicted_class"] in (0, 1)
    assert body["class_label"] in ("Alto Risco", "Baixo Risco")
    assert sum(body["probabilities"].values()) == pytest.approx(1.0, abs=1e-3)
    assert body["risk_score_percent"] == round(body["probabilities"]["1"] * 100)
    assert body["recommendation"]


def test_predict_first_admission(client, payload):
    payload["is_first_admission"] = True
    assert client.post(URL, json=payload).status_code == 200


def test_predict_503_without_model(client_without_model, payload):
    assert client_without_model.post(URL, json=payload).status_code == 503


# ---------- validação (422) ----------


@pytest.mark.parametrize("field", list(ReadmissionRequest.model_fields))
def test_missing_field(client, payload, field):
    del payload[field]
    assert client.post(URL, json=payload).status_code == 422


@pytest.mark.parametrize(
    "field,value",
    [
        ("age", 200),
        ("age", -1),
        ("charlson_comorbidity_index", 16),
        ("charlson_comorbidity_index", None),
        ("encounter_type", "Teleconsulta"),
        ("disease_severity", "Fatal"),
        ("is_first_admission", "talvez"),
    ],
)
def test_invalid_value(client, payload, field, value):
    payload[field] = value
    assert client.post(URL, json=payload).status_code == 422


def test_unknown_field_rejected(client, payload):
    payload["campo_inventado"] = 1
    assert client.post(URL, json=payload).status_code == 422


def test_removed_fields_are_rejected(client, payload):
    # Campos do formulário antigo (38 variáveis) não fazem mais parte do contrato.
    payload["bmi"] = 28.5
    assert client.post(URL, json=payload).status_code == 422


# ---------- feature engineering ----------


def features(payload, **overrides) -> dict:
    return ml.build_features(ReadmissionRequest(**{**payload, **overrides}))


def test_renames(payload):
    f = features(payload)
    assert f["baseline_charlson_comorbidity_index"] == 3
    assert "charlson_comorbidity_index" not in f and "is_first_admission" not in f


@pytest.mark.parametrize("first,flag", [(True, 1), (False, 0)])
def test_first_admission_flag(payload, first, flag):
    assert features(payload, is_first_admission=first)["first_admission_flag"] == flag


def test_dataframe_follows_model_column_order(client, payload):
    model = client.app.state.model
    df = ml.build_dataframe(ReadmissionRequest(**payload), model)
    assert list(df.columns) == list(model.feature_names_in_)
    assert df.shape == (1, len(model.feature_names_in_))
