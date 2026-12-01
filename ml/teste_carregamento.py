"""Teste standalone do artefato v2.0: python ml/teste_carregamento.py."""

from pathlib import Path

import joblib
import pandas as pd

MODEL_PATH = Path(__file__).resolve().parents[1] / "backend" / "model" / "modelo_nb.joblib"
MODEL_COLUMNS = [
    "age",
    "baseline_charlson_comorbidity_index",
    "encounter_type",
    "disease_severity",
    "first_admission_flag",
]
EXAMPLE_INPUT = {
    "age": 72,
    "baseline_charlson_comorbidity_index": 3,
    "encounter_type": "Emergency",
    "disease_severity": "Moderate",
    "first_admission_flag": 0,
}


def main():
    pipeline = joblib.load(MODEL_PATH)
    columns = list(pipeline.feature_names_in_)
    assert columns == MODEL_COLUMNS, f"Assinatura incompatível: {columns}"
    assert list(pipeline.classes_) == [0, 1]

    frame = pd.DataFrame([EXAMPLE_INPUT], columns=MODEL_COLUMNS)
    probabilities = pipeline.predict_proba(frame)[0]
    assert len(probabilities) == 2
    assert abs(sum(probabilities) - 1) < 1e-6

    print(f"Artefato: {MODEL_PATH}")
    print(f"Classe: {int(probabilities[1] >= 0.5)}")
    print(f"Probabilidade estimada de readmissão em 30 dias: {probabilities[1]:.4f}")


if __name__ == "__main__":
    main()
