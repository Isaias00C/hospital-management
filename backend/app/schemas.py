"""Modelos Pydantic de entrada e saída da API.

A entrada usa nomes "amigáveis". A conversão para os nomes que o pipeline
espera é feita em `app/ml.py`.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ReadmissionRequest(BaseModel):
    """Entrada enxuta: as 5 variáveis escolhidas por seleção forward (ml/selecao_forward.py)."""

    # Campos desconhecidos são rejeitados: evita typos silenciosos no frontend.
    model_config = ConfigDict(extra="forbid")

    age: int = Field(ge=0, le=110, description="Idade do paciente (anos)")
    charlson_comorbidity_index: int = Field(
        ge=0, le=15, description="Índice de comorbidades de Charlson"
    )
    encounter_type: Literal["Emergency", "Inpatient", "Outpatient"]
    disease_severity: Literal["Mild", "Moderate", "Severe", "Critical"]
    is_first_admission: bool = Field(description="True se não houver internação anterior")


class ReadmissionResponse(BaseModel):
    predicted_class: Literal[0, 1]
    class_label: Literal["Baixo Risco", "Alto Risco"]
    probabilities: dict[str, float]
    risk_score_percent: int
    recommendation: str
    model_version: str


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    model_loaded: bool
    model_version: str
    sklearn_version: str
