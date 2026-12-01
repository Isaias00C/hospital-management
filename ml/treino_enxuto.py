"""Treina o modelo ENXUTO (5 variáveis) e salva em backend/model/modelo_nb.joblib.

Uso (na pasta ml/, com os CSVs do Kaggle em ml/data/):
    python treino_enxuto.py

Versão 2.1: CategoricalNB no lugar do GaussianNB, com as MESMAS 5 entradas
(o formulário e a API não mudam). A escolha foi feita em experimentos_nb.py,
por validação cruzada só no treino, com folds separados por paciente.

Pré-processamento dentro do pipeline (o .joblib recebe as 5 colunas cruas):
  - idade -> 6 faixas por quantil (KBinsDiscretizer);
  - Charlson -> categoria 0..8 (valores acima de 8 contam como 8);
  - tipo de atendimento x gravidade -> UMA variável com 12 combinações.
    O Naive Bayes trata cada variável como independente e não enxerga
    interações. No dado, "Critical" readmite 61% na emergência e 6% na
    internação; separadas, essas variáveis escondem esse padrão;
  - primeira internação -> 0/1.

Protocolo de teste igual ao da v2.0 (80/20 estratificado, random_state=42),
para comparar as versões no mesmo conjunto de teste.
"""

import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.metrics import (accuracy_score, balanced_accuracy_score,
                             confusion_matrix, f1_score, precision_score,
                             recall_score, roc_auc_score)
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
    """Pipeline v2.1: discretização + combinação tipo x gravidade -> CategoricalNB.

    Só usa funções do scikit-learn/numpy, para o backend carregar o .joblib
    sem precisar importar código deste projeto.
    """
    tipo_x_gravidade = Pipeline([
        ("codigos", OrdinalEncoder(categories=[TIPOS, GRAVIDADES])),
        # código combinado = tipo * 4 + gravidade  ->  0..11
        ("combina", FunctionTransformer(np.dot, kw_args={"b": np.array([[len(GRAVIDADES)], [1]])})),
    ])
    pre = ColumnTransformer([
        ("idade", KBinsDiscretizer(n_bins=FAIXAS_IDADE, encode="ordinal",
                                   strategy="quantile"), ["age"]),
        ("charlson", FunctionTransformer(np.clip, kw_args={"a_min": 0, "a_max": CHARLSON_MAX}),
         ["baseline_charlson_comorbidity_index"]),
        ("tipo_gravidade", tipo_x_gravidade, ["encounter_type", "disease_severity"]),
        ("primeira", OrdinalEncoder(categories=[[0, 1]]), ["first_admission_flag"]),
    ])
    nb = CategoricalNB(min_categories=[FAIXAS_IDADE, CHARLSON_MAX + 1,
                                       len(TIPOS) * len(GRAVIDADES), 2])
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

    print(f"Teste: {len(yte)} registros ({int(yte.sum())} readmissões)\n")
    print(f"{'métrica':22s} {'modelo v2.1':>12s} {'sempre 0':>10s}")
    for nome, valor in resultado.items():
        if nome == "matriz_confusao" or valor is None:
            continue
        base = baseline[nome]
        print(f"{nome:22s} {valor:12.4f} {base if base is None else f'{base:10.4f}'}")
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
