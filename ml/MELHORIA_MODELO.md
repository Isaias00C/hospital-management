# Melhoria do modelo — v2.0 → v2.1

**Objetivo:** melhorar o desempenho mantendo o Naive Bayes (requisito do trabalho) e as
mesmas 5 entradas do formulário (o contrato da API não muda).

**Resultado:** troca de `GaussianNB` por `CategoricalNB` e combinação de
`encounter_type` × `disease_severity` em uma única variável.

## Resultado no conjunto de teste

Mesmo split da v2.0 (80/20 estratificado, `random_state=42`): 2.643 registros, 873 readmissões.

| Métrica | Sempre "não readmite" | v2.0 (GaussianNB) | **v2.1 (CategoricalNB)** |
|---|---|---|---|
| Acurácia | 0,6697 | 0,6712 | **0,7003** |
| Acurácia balanceada | 0,5000 | 0,6256 | **0,6346** |
| Precisão macro | 0,3348 | — | **0,6545** |
| Recall macro | 0,5000 | — | **0,6346** |
| F1 macro | 0,4011 | 0,6263 | **0,6401** |
| AUC-ROC | — | 0,6855 | **0,7295** |
| Precisão (readmissão) | 0 | 0,5023 | **0,5588** |
| Recall (readmissão) | 0 | **0,4914** | 0,4410 |

Matrizes de confusão `[[VN, FP], [FN, VP]]`:

- v2.0: `[[1345, 425], [444, 429]]`
- v2.1: `[[1466, 304], [488, 385]]`

A v2.1 erra menos no geral e gera menos alarmes falsos (304 contra 425), mas identifica um
pouco menos de readmitidos (385 contra 429). A troca de recall por precisão é controlável
pelo prior das classes (ver abaixo).

## Como a variante foi escolhida

`experimentos_nb.py` compara as variantes **só no treino**, com validação cruzada de 5 folds
separados **por paciente** (`StratifiedGroupKFold`). A base tem 13.214 internações de 5.000
pacientes; sem agrupar, a mesma pessoa poderia estar em treino e validação. O teste não foi
usado na escolha.

| Variante (limiar 0,5) | AUC-ROC | Acurácia | Acur. balanceada | F1 macro | Recall readm. |
|---|---|---|---|---|---|
| Sempre 0 (baseline) | — | 0,6698 | 0,5000 | 0,4011 | 0,0000 |
| GaussianNB (v2.0) | 0,6869 | 0,6716 | 0,6208 | 0,6225 | 0,4712 |
| GaussianNB + Yeo-Johnson | 0,6885 | 0,6728 | 0,6229 | 0,6246 | 0,4761 |
| CategoricalNB sem interação | 0,7050 | 0,6933 | 0,6283 | 0,6332 | 0,4368 |
| **CategoricalNB + tipo × gravidade (v2.1)** | **0,7266** | **0,7056** | 0,6359 | 0,6421 | 0,4305 |
| v2.1 com priors 50/50 | 0,7266 | 0,6624 | **0,6695** | **0,6474** | **0,6903** |

A v2.1 teve AUC maior que a v2.0 em todos os 5 folds (média 0,727 ± 0,017 contra 0,687 ± 0,013).
Variações de número de faixas de idade (4 a 12) e de `alpha` mudaram a AUC em menos de 0,003.

## Por que funcionou

**1. CategoricalNB em vez de GaussianNB.** O GaussianNB supõe que cada variável numérica
segue uma curva normal dentro de cada classe. No dado, a relação é em degraus:

- Charlson 0–2: 22–24% de readmissão; Charlson ≥ 3: ~44%;
- idade: 21% (até 28 anos) subindo até 46% (acima de 66).

O CategoricalNB aprende a taxa de cada faixa diretamente, sem supor formato de curva.
As outras três entradas já eram categorias.

**2. Combinação tipo de atendimento × gravidade.** O Naive Bayes trata as variáveis como
independentes e não enxerga interações. Taxa de readmissão no treino:

| | Mild | Moderate | Severe | Critical |
|---|---|---|---|---|
| Emergency | 25% | 35% | 58% | **61%** |
| Inpatient | 25% | 29% | 36% | **6%** |
| Outpatient | 21% | 27% | 49% | **50%** |

Isolada, "Critical" parecia ter risco menor que "Severe". Na verdade isso só ocorre em
internações (*Inpatient*); uma hipótese é que muitos desses pacientes morrem no hospital
(`in_hospital_mortality`) e não chegam a ser readmitidos. Combinadas em uma variável de 12
categorias, o modelo passa a ver esse padrão.

## Desbalanceamento (67/33)

Balancear as classes no Naive Bayes equivale a trocar o prior `P(classe)`, que só desloca o
limiar de decisão. A AUC não muda (0,7266 nos dois casos) porque a ordem dos pacientes por
risco é a mesma. Com priors 50/50 o recall dos readmitidos sobe de 43% para 69% e a acurácia
cai de 70,6% para 66,2%.

O modelo entregue mantém o prior dos dados (maior acurácia). Para priorizar encontrar
readmitidos, basta em `treino_enxuto.py`:

```python
modelo = pipeline_categorico().set_params(nb__class_prior=[0.5, 0.5]).fit(Xtr, ytr)
```

O SMOTE não foi usado: no Naive Bayes ele rende pouco além do ajuste do prior e exigiria
outra biblioteca (`imbalanced-learn`).

## Implementação

O pré-processamento fica dentro do pipeline salvo; o backend continua enviando as 5 colunas
cruas, e o `.joblib` usa só funções do scikit-learn e do numpy:

| Entrada | Transformação |
|---|---|
| `age` | `KBinsDiscretizer(n_bins=6, strategy="quantile")` |
| `baseline_charlson_comorbidity_index` | `np.clip(0, 8)` (o máximo observado é 8; a API aceita até 15) |
| `encounter_type`, `disease_severity` | `OrdinalEncoder` → código `tipo × 4 + gravidade` (0–11) |
| `first_admission_flag` | `OrdinalEncoder` (0/1) |

## Reproduzir

```bash
cd ml
python experimentos_nb.py   # tabela de comparação (CV no treino, por paciente)
python treino_enxuto.py     # treina a v2.1, mostra métricas de teste e salva o .joblib
```

## Limitações que continuam

- As 5 variáveis foram escolhidas na v2.0 consultando o conjunto de teste
  (ver `SELECAO_VARIAVEIS.md`), então as métricas de teste ainda podem estar um pouco otimistas.
- O split final de teste é estratificado, não por paciente (mantido para comparar com a v2.0).
- As probabilidades do Naive Bayes não foram calibradas; o "% de risco" é uma pontuação
  relativa, não uma probabilidade confiável.
- O dataset é sintético; a explicação da interação tipo × gravidade é uma hipótese.
