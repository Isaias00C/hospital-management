"""Inferência: converte a requisição em DataFrame e executa o pipeline.

O pipeline salvo (`ColumnTransformer` + `CategoricalNB`, ver ml/treino_enxuto.py)
faz o pré-processamento sozinho. Aqui só renomeamos os campos e criamos a flag de primeira internação.
"""

from pathlib import Path

import joblib
import pandas as pd

from app.schemas import ReadmissionRequest, ReadmissionResponse

# Colunas na ordem do treino (ml/treino_enxuto.py); exigidas no artefato.
MODEL_COLUMNS = [
    "age",
    "baseline_charlson_comorbidity_index",
    "encounter_type",
    "disease_severity",
    "first_admission_flag",
]

# Campos "amigáveis" da API -> nomes usados no treino.
RENAMES = {
    "charlson_comorbidity_index": "baseline_charlson_comorbidity_index",
}


def load_model(path: Path):
    """Carrega o pipeline treinado. Levanta FileNotFoundError se não existir."""
    if not path.is_file():
        raise FileNotFoundError(f"Modelo não encontrado em {path}")
    model = joblib.load(path)
    columns = list(getattr(model, "feature_names_in_", []))
    classes = list(getattr(model, "classes_", []))
    if columns != MODEL_COLUMNS or classes != [0, 1] or not hasattr(model, "predict_proba"):
        raise ValueError(
            "Artefato incompatível com o contrato v2.0: "
            f"colunas={columns}, classes={classes}"
        )
    return model


def build_features(req: ReadmissionRequest) -> dict:
    """Renomeia campos e converte `is_first_admission` na flag usada no treino."""
    data = req.model_dump()
    for old, new in RENAMES.items():
        data[new] = data.pop(old)
    data["first_admission_flag"] = int(data.pop("is_first_admission"))
    return data


def build_dataframe(req: ReadmissionRequest, model) -> pd.DataFrame:
    """Monta o DataFrame de uma linha com as colunas na ordem que o modelo espera."""
    columns = list(model.feature_names_in_)
    return pd.DataFrame([build_features(req)], columns=columns)


def recommendation(predicted_class: int, risk_score: int) -> str:
    """Texto descritivo; mantém o campo da resposta sem sugerir conduta clínica."""
    if predicted_class == 1:
        return (
            "O protótipo classificou esta entrada como alto risco de readmissão em até "
            "30 dias. A estimativa foi produzida para demonstração acadêmica e não "
            "define acompanhamento ou tratamento."
        )
    return (
        "O protótipo classificou esta entrada como baixo risco de readmissão em até "
        "30 dias. Isso não exclui readmissão nem determina acompanhamento ou tratamento."
    )


def predict(model, req: ReadmissionRequest, model_version: str) -> ReadmissionResponse:
    df = build_dataframe(req, model)
    proba = model.predict_proba(df)[0]
    prob_1 = float(proba[list(model.classes_).index(1)])
    prob_0 = 1.0 - prob_1

    predicted_class = int(prob_1 >= 0.5)
    risk_score = round(prob_1 * 100)
    return ReadmissionResponse(
        predicted_class=predicted_class,
        class_label="Alto Risco" if predicted_class == 1 else "Baixo Risco",
        probabilities={"0": round(prob_0, 4), "1": round(prob_1, 4)},
        risk_score_percent=risk_score,
        recommendation=recommendation(predicted_class, risk_score),
        model_version=model_version,
    )
