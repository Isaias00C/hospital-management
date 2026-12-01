"""Seleção de variáveis para enxugar o formulário do HospPredict.

Uso (a partir da pasta ml/, com os CSVs do Kaggle em ml/data/):
    python selecao_variaveis.py            # usa ./data
    python selecao_variaveis.py --data caminho/dos/csvs

O que faz:
  1. Reproduz a base final do notebook 01/02 (mesmo join e feature engineering).
  2. Mede a associação de cada variável com `readmission_30d`:
       - numéricas: Mann-Whitney U (p-valor) + correlação ponto-bisserial
       - categóricas: qui-quadrado (p-valor) + V de Cramér
       - todas: informação mútua e AUC univariada (CV 5 folds, só aquela variável)
     O ranking final usa a AUC univariada, que é comparável entre numéricas e
     categóricas (a informação mútua é ruidosa para variáveis contínuas).
  3. Lista pares de numéricas redundantes (|Spearman| >= 0.7).
  4. Compara o modelo COMPLETO com o ENXUTO e com os top-k por AUC univariada,
     usando validação cruzada estratificada (5 folds) com o mesmo pipeline
     (ColumnTransformer + GaussianNB).

Saídas (em ./saida_selecao/): ranking_variaveis.csv, comparacao_modelos.csv,
curva_auc_vs_k.png.
"""

import argparse
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, mannwhitneyu, pointbiserialr, spearmanr
from sklearn.compose import ColumnTransformer
from sklearn.feature_selection import mutual_info_classif
from sklearn.impute import SimpleImputer
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.naive_bayes import GaussianNB
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

warnings.filterwarnings("ignore")
RANDOM_STATE = 42

NUMERIC = [
    "age", "baseline_charlson_comorbidity_index", "baseline_bmi",
    "length_of_stay_days", "revisit_count", "days_since_last_discharge_filled",
    "systolic_bp", "diastolic_bp", "heart_rate", "respiratory_rate",
    "temperature", "spo2", "glucose", "creatinine", "hemoglobin", "wbc_count",
    "num_medications", "num_therapeutic_classes",
]
CATEGORICAL = [
    "gender", "smoker_status", "socioeconomic_tier", "residential_zone",
    "marital_status", "is_elderly", "encounter_type", "admission_urgency",
    "department", "los_category", "first_admission_flag", "disease_category",
    "disease_severity", "polypharmacy_flag", "has_high_risk_med",
    "has_anticoagulant", "has_insulin", "has_diuretic", "has_beta_blocker",
    "has_ace_arb",
]
ALL_FEATURES = NUMERIC + CATEGORICAL

# Proposta de formulário enxuto (hipótese a ser confirmada pelos números).
# Sem as variáveis derivadas (is_elderly, los_category, polypharmacy_flag),
# que são redundantes com age, length_of_stay_days e num_medications.
ENXUTO = [
    "age", "baseline_charlson_comorbidity_index",
    "encounter_type", "department", "length_of_stay_days", "revisit_count",
    "first_admission_flag", "days_since_last_discharge_filled",
    "disease_severity", "wbc_count", "creatinine",
    "num_medications", "has_high_risk_med",
]


# --------------------------------------------------------------------------- #
# 1. Base final (mesmo feature engineering dos notebooks)
# --------------------------------------------------------------------------- #
def carregar_base(data_dir: Path, excluir_obitos: bool = True) -> tuple[pd.DataFrame, pd.Series]:
    """Base final: X (38 variáveis) e y (`readmission_30d`).

    Por padrão exclui as internações com óbito hospitalar (~10%). Quem morre na
    internação não tem como ser readmitido, mas aparece com `readmission_30d = 0`;
    mantê-los ensina ao modelo que gravidade extrema "protege" contra readmissão
    (88% das internações Inpatient/Critical terminam em óbito). A previsão só faz
    sentido para quem recebe alta vivo. Ver ml/MELHORIA_MODELO.md.
    """
    X, y, _ = carregar_base_com_pacientes(data_dir, excluir_obitos)
    return X, y


def carregar_base_com_pacientes(
    data_dir: Path, excluir_obitos: bool = True
) -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    """Igual a `carregar_base`, mas também devolve o `patient_id` de cada linha.

    Usado para separar os folds da validação cruzada por paciente.
    """
    patients = pd.read_csv(data_dir / "patients.csv")
    visits = pd.read_csv(data_dir / "visits_encounters.csv")
    clinical = pd.read_csv(data_dir / "clinical_details.csv")
    pharmacy = pd.read_csv(data_dir / "pharmacy_prescriptions.csv")

    ph = pharmacy.copy()
    for col, cls in {
        "is_anticoagulant": "Anticoagulant",
        "is_beta_blocker": "Beta-Blocker",
        "is_diuretic": "Loop Diuretic",
        "is_insulin": "Basal Insulin",
        "is_ace_arb": "ACE Inhibitor",
    }.items():
        ph[col] = (ph["therapeutic_class"] == cls).astype(int)
    ph_agg = ph.groupby("encounter_id").agg(
        num_medications=("ndc_code", "nunique"),
        num_therapeutic_classes=("therapeutic_class", "nunique"),
        has_high_risk_med=("high_risk_medication_flag", "max"),
        has_anticoagulant=("is_anticoagulant", "max"),
        has_insulin=("is_insulin", "max"),
        has_diuretic=("is_diuretic", "max"),
        has_beta_blocker=("is_beta_blocker", "max"),
        has_ace_arb=("is_ace_arb", "max"),
    ).reset_index()
    ph_agg["polypharmacy_flag"] = (ph_agg["num_medications"] >= 5).astype(int)

    clin = clinical.rename(columns={
        "systolic_bp_mmhg": "systolic_bp", "diastolic_bp_mmhg": "diastolic_bp",
        "heart_rate_bpm": "heart_rate", "respiratory_rate_bpm": "respiratory_rate",
        "temperature_celsius": "temperature", "spo2_percent": "spo2",
        "blood_glucose_mg_dl": "glucose", "serum_creatinine_mg_dl": "creatinine",
        "hemoglobin_g_dl": "hemoglobin", "white_blood_cell_count": "wbc_count",
    }).groupby("encounter_id").last().reset_index()
    clin_cols = ["encounter_id", "systolic_bp", "diastolic_bp", "heart_rate",
                 "respiratory_rate", "temperature", "spo2", "glucose",
                 "creatinine", "hemoglobin", "wbc_count",
                 "disease_category", "disease_severity"]
    clin = clin[clin_cols]

    v = visits.copy()
    v["los_category"] = pd.cut(v["length_of_stay_days"], bins=[0, 1, 3, 7, 60],
                               labels=["0-1", "2-3", "4-7", "8+"], right=True)
    v["first_admission_flag"] = v["days_since_last_discharge"].isnull().astype(int)
    v["days_since_last_discharge_filled"] = v["days_since_last_discharge"].fillna(-1)

    p = patients.copy()
    p["is_elderly"] = (p["age"] >= 65).astype(int)
    p_cols = ["patient_id", "age", "is_elderly", "gender",
              "baseline_charlson_comorbidity_index", "baseline_bmi",
              "smoker_status", "socioeconomic_tier", "residential_zone",
              "marital_status"]

    df = (v.merge(p[p_cols], on="patient_id", how="left", validate="m:1")
           .merge(clin, on="encounter_id", how="left", validate="1:1")
           .merge(ph_agg, on="encounter_id", how="left", validate="1:1"))
    if excluir_obitos:
        df = df[df["in_hospital_mortality"] == 0].reset_index(drop=True)
    y = df["readmission_30d"].astype(int)
    X = df[ALL_FEATURES].copy()
    for c in CATEGORICAL:  # trata tudo que é categórico como string p/ os testes
        X[c] = X[c].astype("object")
    return X, y, df["patient_id"]


# --------------------------------------------------------------------------- #
# 2. Associação com o alvo
# --------------------------------------------------------------------------- #
def cramers_v(x: pd.Series, y: pd.Series) -> tuple[float, float]:
    tab = pd.crosstab(x.fillna("NA"), y)
    chi2, p, _, _ = chi2_contingency(tab)
    n = tab.values.sum()
    k = min(tab.shape) - 1
    return float(np.sqrt(chi2 / (n * k))) if k > 0 else 0.0, float(p)


def ranking(X: pd.DataFrame, y: pd.Series) -> pd.DataFrame:
    rows = []
    for c in NUMERIC:
        s = X[c].fillna(X[c].median())
        r, _ = pointbiserialr(y, s)
        p = mannwhitneyu(s[y == 1], s[y == 0]).pvalue
        rows.append({"variavel": c, "tipo": "numérica", "forca": abs(r),
                     "medida": "|r ponto-bisserial|", "p_valor": p})
    for c in CATEGORICAL:
        v, p = cramers_v(X[c], y)
        rows.append({"variavel": c, "tipo": "categórica", "forca": v,
                     "medida": "V de Cramér", "p_valor": p})

    # informação mútua por variável original
    Xm = X.copy()
    for c in NUMERIC:
        Xm[c] = Xm[c].fillna(Xm[c].median())
    for c in CATEGORICAL:
        Xm[c] = Xm[c].fillna("NA").astype("category").cat.codes
    mi = mutual_info_classif(Xm[ALL_FEATURES], y,
                             discrete_features=[c in CATEGORICAL for c in ALL_FEATURES],
                             random_state=RANDOM_STATE)
    out = pd.DataFrame(rows).set_index("variavel")
    out["info_mutua"] = pd.Series(mi, index=ALL_FEATURES)
    out["significativa_5pct"] = out["p_valor"] < 0.05
    return out.sort_values("info_mutua", ascending=False)


def pares_redundantes(X: pd.DataFrame, limite: float = 0.7) -> pd.DataFrame:
    rho = X[NUMERIC].fillna(X[NUMERIC].median()).corr(method="spearman")
    pares = [(a, b, rho.loc[a, b]) for i, a in enumerate(NUMERIC)
             for b in NUMERIC[i + 1:] if abs(rho.loc[a, b]) >= limite]
    return pd.DataFrame(pares, columns=["var_a", "var_b", "spearman"])


# --------------------------------------------------------------------------- #
# 3. Comparação de modelos (mesmo pipeline do treino)
# --------------------------------------------------------------------------- #
def pipeline(cols: list[str]) -> Pipeline:
    num = [c for c in cols if c in NUMERIC]
    cat = [c for c in cols if c in CATEGORICAL]
    pre = ColumnTransformer([
        ("num", Pipeline([("imp", SimpleImputer(strategy="median")),
                          ("sc", StandardScaler())]), num),
        ("cat", Pipeline([("imp", SimpleImputer(strategy="most_frequent")),
                          ("oh", OneHotEncoder(handle_unknown="ignore",
                                               sparse_output=False))]), cat),
    ], remainder="drop")
    return Pipeline([("pre", pre), ("nb", GaussianNB())])


def avaliar(X: pd.DataFrame, y: pd.Series, cols: list[str]) -> dict:
    cv = StratifiedKFold(5, shuffle=True, random_state=RANDOM_STATE)
    r = cross_validate(pipeline(cols), X[cols], y, cv=cv,
                       scoring={"auc": "roc_auc", "f1m": "f1_macro",
                                "acc": "accuracy"})
    return {"n_variaveis": len(cols),
            "auc_roc": r["test_auc"].mean(), "auc_dp": r["test_auc"].std(),
            "f1_macro": r["test_f1m"].mean(), "acuracia": r["test_acc"].mean()}


def main(data_dir: Path) -> None:
    out_dir = Path("saida_selecao")
    out_dir.mkdir(exist_ok=True)

    X, y = carregar_base(data_dir)
    print(f"Base: {X.shape[0]} linhas, {X.shape[1]} variáveis, "
          f"{y.mean():.1%} readmitidos\n")

    rk = ranking(X, y)

    red = pares_redundantes(X)
    print("=== Pares de numéricas redundantes (|Spearman| >= 0.7) ===")
    print(red.round(3).to_string(index=False) if len(red) else "nenhum", "\n")

    rk["auc_univariada"] = [avaliar(X, y, [c])["auc_roc"] for c in rk.index]
    rk = rk.sort_values("auc_univariada", ascending=False)
    rk.to_csv(out_dir / "ranking_variaveis.csv", float_format="%.4g")
    print("=== Ranking por AUC univariada (NB, CV 5 folds) ===")
    print(rk[["tipo", "forca", "p_valor", "info_mutua", "auc_univariada"]]
          .round(4).to_string(), "\n")
    ordem = list(rk.index)
    linhas = {"completo (38)": avaliar(X, y, ALL_FEATURES),
              f"enxuto ({len(ENXUTO)})": avaliar(X, y, ENXUTO)}
    ks = [4, 6, 8, 10, 12, 15, 20, 25, 30]
    curva = {k: avaliar(X, y, ordem[:k]) for k in ks}
    for k, v in curva.items():
        linhas[f"top-{k} por AUC univ."] = v
    comp = pd.DataFrame(linhas).T
    comp.to_csv(out_dir / "comparacao_modelos.csv", float_format="%.4f")
    print("=== Validação cruzada (5 folds), GaussianNB ===")
    print(comp.round(4).to_string(), "\n")

    plt.figure(figsize=(7, 4))
    plt.errorbar(ks, [curva[k]["auc_roc"] for k in ks],
                 yerr=[curva[k]["auc_dp"] for k in ks], marker="o", capsize=3,
                 label="top-k por AUC univariada")
    plt.axhline(linhas["completo (38)"]["auc_roc"], color="gray", ls="--",
                label="modelo completo")
    plt.axhline(linhas[f"enxuto ({len(ENXUTO)})"]["auc_roc"], color="C3", ls=":",
                label="conjunto enxuto proposto")
    plt.xlabel("Número de variáveis")
    plt.ylabel("AUC-ROC (média em 5 folds)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_dir / "curva_auc_vs_k.png", dpi=150)
    print(f"Arquivos salvos em {out_dir.resolve()}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data", type=Path)
    main(ap.parse_args().data)
