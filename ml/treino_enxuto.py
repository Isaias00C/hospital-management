"""Treina o modelo ENXUTO (5 variáveis) e salva em backend/model/modelo_nb.joblib.

Uso (na pasta ml/, com os CSVs do Kaggle em ml/data/):
    python treino_enxuto.py

Versão 2.2:
  - treina SÓ com internações em que o paciente recebeu alta vivo. Óbitos
    hospitalares (~10%) apareciam como "não readmitido" e ensinavam ao modelo que
    gravidade extrema reduz o risco (ver selecao_variaveis.carregar_base);
  - CategoricalNB com as mesmas 5 entradas (o formulário e a API não mudam).
    A combinação tipo de atendimento x gravidade da v2.1 foi removida: sem os
    óbitos ela deixou de ajudar (o ganho vinha do artefato).

A variante foi escolhida em experimentos_nb.py, por validação cruzada só no
treino, com folds separados por paciente.

Pré-processamento dentro do pipeline (o .joblib recebe as 5 colunas cruas):
  - idade -> 6 faixas por quantil (KBinsDiscretizer);
  - Charlson -> categoria 0..8 (valores acima de 8, que não existem na base,
    contam como 8);
  - tipo de atendimento, gravidade e primeira internação -> códigos inteiros.

Teste: 80/20 estratificado, random_state=42.
"""

import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.metrics import (accuracy_score, balanced_accuracy_score,
                             brier_score_loss, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import CategoricalNB
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import (FunctionTransformer, KBinsDiscretizer,
                                   OrdinalEncoder)

import selecao_variaveis as sv

FEATURES = [
    "age",
    "baseline_charlson_comorbidity_index",
    "encounter_type",
    "disease_severity",
    "first_admission_flag",
]
TIPOS = ["Emergency", "Inpatient", "Outpatient"]
GRAVIDADES = ["Mild", "Moderate", "Severe", "Critical"]
FAIXAS_IDADE = 6
CHARLSON_MAX = 8  # maior valor observado na base
MODEL_PATH = Path("../backend/model/modelo_nb.joblib")


def pipeline_categorico() -> Pipeline:
    """Pipeline v2.2: discretização + códigos inteiros -> CategoricalNB.

    Só usa funções do scikit-learn/numpy, para o backend carregar o .joblib
    sem precisar importar código deste projeto.
    """
    pre = ColumnTransformer([
        ("idade", KBinsDiscretizer(n_bins=FAIXAS_IDADE, encode="ordinal",
                                   strategy="quantile"), ["age"]),
        ("charlson", FunctionTransformer(np.clip, kw_args={"a_min": 0, "a_max": CHARLSON_MAX}),
         ["baseline_charlson_comorbidity_index"]),
        ("categorias", OrdinalEncoder(categories=[TIPOS, GRAVIDADES, [0, 1]]),
         ["encounter_type", "disease_severity", "first_admission_flag"]),
    ])
    nb = CategoricalNB(min_categories=[FAIXAS_IDADE, CHARLSON_MAX + 1,
                                       len(TIPOS), len(GRAVIDADES), 2])
    return Pipeline([("pre", pre), ("nb", nb)])


def preparar(X):
    """Converte a flag para int (carregar_base devolve categóricas como object)."""
    X = X[FEATURES].copy()
    X["first_admission_flag"] = X["first_admission_flag"].astype(int)
    return X


def metricas(y_true, proba=None, pred=None) -> dict:
    if pred is None:
        pred = (proba >= 0.5).astype(int)
    return {
        "accuracy": accuracy_score(y_true, pred),
        "balanced_accuracy": balanced_accuracy_score(y_true, pred),
        "precision_macro": precision_score(y_true, pred, average="macro", zero_division=0),
        "recall_macro": recall_score(y_true, pred, average="macro"),
        "f1_macro": f1_score(y_true, pred, average="macro"),
        "precision_readmissao": precision_score(y_true, pred, zero_division=0),
        "recall_readmissao": recall_score(y_true, pred),
        "auc_roc": roc_auc_score(y_true, proba) if proba is not None else None,
        "brier": brier_score_loss(y_true, proba) if proba is not None else None,
        "matriz_confusao": confusion_matrix(y_true, pred).tolist(),
    }


def main() -> None:
    X, y = sv.carregar_base(Path("data"))
    X = preparar(X)
    Xtr, Xte, ytr, yte = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=sv.RANDOM_STATE
    )

    modelo = pipeline_categorico().fit(Xtr, ytr)
    resultado = metricas(yte, proba=modelo.predict_proba(Xte)[:, 1])
    baseline = metricas(yte, pred=DummyClassifier(strategy="most_frequent")
                        .fit(Xtr, ytr).predict(Xte))
    baseline["brier"] = brier_score_loss(yte, np.full(len(yte), ytr.mean()))

    print(f"Base: {len(y)} internações com alta (óbitos excluídos), "
          f"{y.mean():.1%} readmitidos")
    print(f"Teste: {len(yte)} registros ({int(yte.sum())} readmissões)\n")
    print(f"{'métrica':22s} {'modelo v2.2':>12s} {'sempre 0':>10s}")
    for nome, valor in resultado.items():
        if nome == "matriz_confusao" or valor is None:
            continue
        base = baseline[nome]
        print(f"{nome:22s} {valor:12.4f} {'' if base is None else f'{base:10.4f}'}")
    print("matriz [[VN FP], [FN VP]]:", resultado["matriz_confusao"])

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(modelo, MODEL_PATH)
    Path("metricas_enxuto.json").write_text(
        json.dumps({"modelo": resultado, "baseline_sempre_0": baseline}, indent=2)
    )
    print(f"\nModelo salvo em {MODEL_PATH.resolve()}")
    print("Colunas esperadas:", list(modelo.feature_names_in_))


if __name__ == "__main__":
    main()
