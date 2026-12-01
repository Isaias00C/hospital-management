"""Seleção forward de variáveis (GaussianNB) com avaliação honesta no teste.

Uso (na pasta ml/, depois de ter selecao_variaveis.py ao lado):
    python selecao_forward.py --data data

Protocolo:
  - mesmo split do notebook 02 (80/20 estratificado, random_state=42);
  - a escolha das variáveis usa SÓ o treino (AUC-ROC em CV de 5 folds);
  - o tamanho é escolhido pela melhor AUC média de CV no treino;
  - o teste (20%) é usado uma vez, após a escolha.
Candidatas: as variáveis "de formulário". Ficam de fora as derivadas/duplicadas
(is_elderly, los_category, polypharmacy_flag, num_therapeutic_classes), porque
repetem outra variável ou são constantes neste dataset.
"""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.metrics import f1_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split

import selecao_variaveis as sv

EXCLUIDAS = {"is_elderly", "los_category", "polypharmacy_flag", "num_therapeutic_classes"}
CANDIDATAS = [c for c in sv.ALL_FEATURES if c not in EXCLUIDAS]
MAX_PASSOS = 16


def cv_auc(X, y, cols):
    cv = StratifiedKFold(5, shuffle=True, random_state=sv.RANDOM_STATE)
    return cross_val_score(sv.pipeline(cols), X[cols], y, cv=cv,
                           scoring="roc_auc", n_jobs=-1).mean()


def teste(Xtr, ytr, Xte, yte, cols):
    m = sv.pipeline(cols).fit(Xtr[cols], ytr)
    p = m.predict_proba(Xte[cols])[:, 1]
    return roc_auc_score(yte, p), f1_score(yte, (p >= 0.5).astype(int), average="macro")


def main(data_dir: Path):
    out = Path("saida_selecao")
    out.mkdir(exist_ok=True)
    X, y = sv.carregar_base(data_dir)
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, stratify=y,
                                          random_state=sv.RANDOM_STATE)

    escolhidas, linhas = [], []
    for passo in range(1, MAX_PASSOS + 1):
        melhor = max((c for c in CANDIDATAS if c not in escolhidas),
                     key=lambda c: cv_auc(Xtr, ytr, escolhidas + [c]))
        escolhidas.append(melhor)
        a_cv = cv_auc(Xtr, ytr, escolhidas)
        linhas.append({"k": passo, "adicionada": melhor, "auc_cv_treino": a_cv,
                       "features": ",".join(escolhidas)})
        print(f"{passo:2d}  +{melhor:38s} CV={a_cv:.4f}",
              flush=True)

    df = pd.DataFrame(linhas)
    melhor_passo = int(df.loc[df.auc_cv_treino.idxmax(), "k"])
    finais = escolhidas[:melhor_passo]
    auc_teste, f1_teste = teste(Xtr, ytr, Xte, yte, finais)
    print(f"Escolhidas por CV ({melhor_passo}): {finais}")
    print(f"Teste final: AUC={auc_teste:.4f} F1-macro={f1_teste:.4f}")
    df.to_csv(out / "forward.csv", index=False, float_format="%.4f")

    plt.figure(figsize=(7, 4))
    plt.plot(df.k, df.auc_cv_treino, marker="o", label="CV no treino")
    plt.axvline(melhor_passo, color="gray", ls="--", label="tamanho escolhido")
    plt.xlabel("Número de variáveis (seleção forward)")
    plt.ylabel("AUC-ROC")
    plt.legend()
    plt.tight_layout()
    plt.savefig(out / "forward_auc.png", dpi=150)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data", type=Path)
    main(ap.parse_args().data)
