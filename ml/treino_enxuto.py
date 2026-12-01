"""Treina o modelo ENXUTO (5 variáveis) e salva em backend/model/modelo_nb.joblib.

Uso (na pasta ml/, com os CSVs do Kaggle em ml/data/):
    python treino_enxuto.py

Mesmo protocolo do notebook 02_treino: split 80/20 estratificado (random_state=42),
pipeline ColumnTransformer (imputação + StandardScaler/OneHot) -> GaussianNB.
A escolha das 5 variáveis está em selecao_forward.py (seleção forward só no treino).
"""

import json
from pathlib import Path

import joblib
from sklearn.metrics import (accuracy_score, f1_score, precision_score,
                             recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split

import selecao_variaveis as sv

FEATURES = [
    "age",
    "baseline_charlson_comorbidity_index",
    "encounter_type",
    "disease_severity",
    "first_admission_flag",
]
MODEL_PATH = Path("../backend/model/modelo_nb.joblib")


def main() -> None:
    X, y = sv.carregar_base(Path("data"))
    Xtr, Xte, ytr, yte = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=sv.RANDOM_STATE
    )

    modelo = sv.pipeline(FEATURES).fit(Xtr[FEATURES], ytr)
    proba = modelo.predict_proba(Xte[FEATURES])[:, 1]
    pred = (proba >= 0.5).astype(int)

    metricas = {
        "accuracy": accuracy_score(yte, pred),
        "precision_macro": precision_score(yte, pred, average="macro"),
        "recall_macro": recall_score(yte, pred, average="macro"),
        "f1_macro": f1_score(yte, pred, average="macro"),
        "auc_roc": roc_auc_score(yte, proba),
    }
    for nome, valor in metricas.items():
        print(f"{nome:16s} {valor:.4f}")

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(modelo, MODEL_PATH)
    Path("metricas_enxuto.json").write_text(json.dumps(metricas, indent=2))
    print(f"\nModelo salvo em {MODEL_PATH.resolve()}")
    print("Colunas esperadas:", list(modelo.feature_names_in_))


if __name__ == "__main__":
    main()
