"""Compara variantes de Naive Bayes com as mesmas 5 entradas do formulário.

Uso (na pasta ml/, com os CSVs do Kaggle em ml/data/):
    python experimentos_nb.py

Protocolo:
  - mesmo split da v2.0 (80/20 estratificado, random_state=42);
  - a comparação usa SÓ o treino: validação cruzada de 5 folds com os folds
    separados por paciente (StratifiedGroupKFold), para que internações da mesma
    pessoa não fiquem em treino e validação ao mesmo tempo;
  - o teste não participa da escolha; ele é usado uma vez em treino_enxuto.py.

Saída: tabela no terminal e em saida_experimentos/comparacao_nb.csv.
"""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, f1_score,
                             recall_score, roc_auc_score)
from sklearn.model_selection import (StratifiedGroupKFold, cross_val_predict,
                                     train_test_split)
from sklearn.naive_bayes import CategoricalNB
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import (FunctionTransformer, KBinsDiscretizer,
                                   OrdinalEncoder, PowerTransformer)

import selecao_variaveis as sv
from treino_enxuto import (CHARLSON_MAX, FAIXAS_IDADE, FEATURES, GRAVIDADES,
                           TIPOS, pipeline_categorico, preparar)


def gaussiano_v20() -> Pipeline:
    """Modelo v2.0: StandardScaler/OneHot -> GaussianNB."""
    return sv.pipeline(FEATURES)


def gaussiano_power() -> Pipeline:
    """GaussianNB com Yeo-Johnson, que aproxima as numéricas de uma normal."""
    modelo = sv.pipeline(FEATURES)
    modelo.named_steps["pre"].transformers[0][1].steps[1] = ("sc", PowerTransformer())
    return modelo


def categorico_sem_interacao() -> Pipeline:
    """CategoricalNB com tipo de atendimento e gravidade como variáveis separadas."""
    pre = ColumnTransformer([
        ("idade", KBinsDiscretizer(n_bins=FAIXAS_IDADE, encode="ordinal",
                                   strategy="quantile"), ["age"]),
        ("charlson", FunctionTransformer(np.clip, kw_args={"a_min": 0, "a_max": CHARLSON_MAX}),
         ["baseline_charlson_comorbidity_index"]),
        ("cats", OrdinalEncoder(categories=[TIPOS, GRAVIDADES, [0, 1]]),
         ["encounter_type", "disease_severity", "first_admission_flag"]),
    ])
    nb = CategoricalNB(min_categories=[FAIXAS_IDADE, CHARLSON_MAX + 1,
                                       len(TIPOS), len(GRAVIDADES), 2])
    return Pipeline([("pre", pre), ("nb", nb)])


def categorico_priors_iguais() -> Pipeline:
    """v2.1 com priors 50/50: equivale a baixar o limiar de decisão."""
    modelo = pipeline_categorico()
    modelo.set_params(nb__class_prior=[0.5, 0.5])
    return modelo


MODELOS = {
    "Sempre 0 (baseline)": lambda: DummyClassifier(strategy="most_frequent"),
    "GaussianNB (v2.0)": gaussiano_v20,
    "GaussianNB + Yeo-Johnson": gaussiano_power,
    "CategoricalNB sem interação": categorico_sem_interacao,
    "CategoricalNB + tipo x gravidade (v2.1)": pipeline_categorico,
    "v2.1 com priors 50/50": categorico_priors_iguais,
}


def main() -> None:
    X, y = sv.carregar_base(Path("data"))
    X = preparar(X)
    pacientes = pd.read_csv(Path("data") / "visits_encounters.csv")["patient_id"]
    # carregar_base preserva a ordem de visits_encounters.csv
    Xtr, _, ytr, _, gtr, _ = train_test_split(
        X, y, pacientes.values, test_size=0.2, stratify=y, random_state=sv.RANDOM_STATE
    )
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=sv.RANDOM_STATE)

    linhas = []
    for nome, construir in MODELOS.items():
        proba = cross_val_predict(clone(construir()), Xtr, ytr, cv=cv, groups=gtr,
                                  method="predict_proba")[:, 1]
        pred = (proba >= 0.5).astype(int)
        linhas.append({
            "modelo": nome,
            "auc_roc": roc_auc_score(ytr, proba) if proba.std() > 0 else float("nan"),
            "acuracia": accuracy_score(ytr, pred),
            "acuracia_balanceada": balanced_accuracy_score(ytr, pred),
            "f1_macro": f1_score(ytr, pred, average="macro"),
            "recall_readmissao": recall_score(ytr, pred),
        })

    tabela = pd.DataFrame(linhas).set_index("modelo")
    print("Validação cruzada no treino (5 folds por paciente, limiar 0,5)\n")
    print(tabela.round(4).to_string())
    saida = Path("saida_experimentos")
    saida.mkdir(exist_ok=True)
    tabela.to_csv(saida / "comparacao_nb.csv")


if __name__ == "__main__":
    main()
