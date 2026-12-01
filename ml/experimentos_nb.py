"""Compara variantes de Naive Bayes com as mesmas 5 entradas do formulário.

Uso (na pasta ml/, com os CSVs do Kaggle em ml/data/):
    python experimentos_nb.py

Protocolo:
  - split 80/20 estratificado, random_state=42;
  - a comparação usa SÓ o treino: validação cruzada de 5 folds com os folds
    separados por paciente (StratifiedGroupKFold), para que internações da mesma
    pessoa não fiquem em treino e validação ao mesmo tempo;
  - o teste não participa da escolha; ele é usado uma vez em treino_enxuto.py.

Roda dois cenários:
  - "com_obitos": base completa, como até a v2.1;
  - "sem_obitos": só internações com alta (base usada a partir da v2.2).
A comparação mostra que o ganho da combinação tipo x gravidade (v2.1) vinha dos
óbitos hospitalares, rotulados como "não readmitido".

Saída: tabelas no terminal e em saida_experimentos/comparacao_nb.csv.
"""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.metrics import (accuracy_score, balanced_accuracy_score,
                             brier_score_loss, f1_score, recall_score,
                             roc_auc_score)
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


def categorico_tipo_x_gravidade() -> Pipeline:
    """Variante da v2.1: tipo de atendimento x gravidade em uma variável (12 códigos)."""
    tipo_x_gravidade = Pipeline([
        ("codigos", OrdinalEncoder(categories=[TIPOS, GRAVIDADES])),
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


def categorico_priors_iguais() -> Pipeline:
    """v2.2 com priors 50/50: equivale a baixar o limiar de decisão."""
    modelo = pipeline_categorico()
    modelo.set_params(nb__class_prior=[0.5, 0.5])
    return modelo


MODELOS = {
    "Sempre 0 (baseline)": lambda: DummyClassifier(strategy="most_frequent"),
    "GaussianNB (v2.0)": gaussiano_v20,
    "GaussianNB + Yeo-Johnson": gaussiano_power,
    "CategoricalNB + tipo x gravidade (v2.1)": categorico_tipo_x_gravidade,
    "CategoricalNB (v2.2)": pipeline_categorico,
    "v2.2 com priors 50/50": categorico_priors_iguais,
}


def comparar(excluir_obitos: bool) -> pd.DataFrame:
    X, y, pacientes = sv.carregar_base_com_pacientes(Path("data"), excluir_obitos)
    X = preparar(X)
    Xtr, _, ytr, _, gtr, _ = train_test_split(
        X, y, pacientes.values, test_size=0.2, stratify=y, random_state=sv.RANDOM_STATE
    )
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=sv.RANDOM_STATE)

    linhas = []
    for nome, construir in MODELOS.items():
        proba = cross_val_predict(clone(construir()), Xtr, ytr, cv=cv, groups=gtr,
                                  method="predict_proba")[:, 1]
        pred = (proba >= 0.5).astype(int)
        constante = proba.std() == 0
        linhas.append({
            "cenario": "sem_obitos" if excluir_obitos else "com_obitos",
            "modelo": nome,
            "n_treino": len(ytr),
            "auc_roc": np.nan if constante else roc_auc_score(ytr, proba),
            "acuracia": accuracy_score(ytr, pred),
            "acuracia_balanceada": balanced_accuracy_score(ytr, pred),
            "f1_macro": f1_score(ytr, pred, average="macro"),
            "recall_readmissao": recall_score(ytr, pred),
            # baseline de calibração: prever sempre a taxa média de readmissão
            "brier": brier_score_loss(ytr, np.full(len(ytr), ytr.mean()) if constante else proba),
        })
    return pd.DataFrame(linhas)


def main() -> None:
    tabela = pd.concat([comparar(False), comparar(True)], ignore_index=True)
    print("Validação cruzada no treino (5 folds por paciente, limiar 0,5)")
    for cenario, parte in tabela.groupby("cenario", sort=False):
        print(f"\n== {cenario} (treino: {parte.n_treino.iloc[0]} internações) ==")
        print(parte.drop(columns=["cenario", "n_treino"]).set_index("modelo")
              .round(4).to_string())
    saida = Path("saida_experimentos")
    saida.mkdir(exist_ok=True)
    tabela.to_csv(saida / "comparacao_nb.csv", index=False, float_format="%.4f")


if __name__ == "__main__":
    main()
