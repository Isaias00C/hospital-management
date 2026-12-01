"""Inferência: converte a requisição em DataFrame e executa o pipeline.

O pipeline salvo (`ColumnTransformer` + `GaussianNB`) faz o pré-processamento
sozinho. Aqui só renomeamos os campos e criamos a flag de primeira internação.
"""

from pathlib import Path

import joblib
import pandas as pd

from app.schemas import ReadmissionRequest, ReadmissionResponse

# Colunas na ordem do treino (ml/treino_enxuto.py). Usada como fallback quando o
# pipeline não expõe `feature_names_in_`.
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
    return joblib.load(path)


def build_features(req: ReadmissionRequest) -> dict:
    """Renomeia campos e converte `is_first_admission` na flag usada no treino."""
    data = req.model_dump()
    for old, new in RENAMES.items():
        data[new] = data.pop(old)
    data["first_admission_flag"] = int(data.pop("is_first_admission"))
    return data


def build_dataframe(req: ReadmissionRequest, model) -> pd.DataFrame:
    """Monta o DataFrame de uma linha com as colunas na ordem que o modelo espera."""
    columns = list(getattr(model, "feature_names_in_", MODEL_COLUMNS))
    # reindex garante a ordem das colunas; os imputers do pipeline tratam NaN.
    return pd.DataFrame([build_features(req)]).reindex(columns=columns)


def recommendation(predicted_class: int, risk_score: int) -> str:
    if predicted_class == 1:
        if risk_score >= 80:
            return (
                "ALTO RISCO CRÍTICO: Agendar follow-up em 48h + telemonitoramento "
                "contínuo + reconciliação medicamentosa + avaliação de suporte social"
            )
        if risk_score >= 60:
            return (
                "ALTO RISCO: Agendar follow-up em 7 dias + telemonitoramento diário "
                "+ reconciliação medicamentosa com farmacêutico"
            )
        return (
            "RISCO MODERADO: Agendar follow-up em 14 dias + orientação de sinais de "
            "alarme + revisão de medicações de alto risco"
        )
    if risk_score >= 40:
        return (
            "RISCO BAIXO-MODERADO: Orientação padrão de alta + sinais de alarme + "
            "contato se piora em 72h"
        )
    return "BAIXO RISCO: Alta padrão com orientações de rotina"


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
