# Melhoria do modelo — v2.0 → v2.1 → v2.2

**Objetivo:** melhorar o desempenho mantendo o Naive Bayes (requisito do trabalho) e as
mesmas 5 entradas do formulário (o contrato da API não muda).

**Versão atual (v2.2):** `CategoricalNB` treinado **só com internações em que o paciente
recebeu alta vivo**.

| Versão | Mudança | Situação |
|---|---|---|
| v2.0 | `GaussianNB`, base completa | Substituída |
| v2.1 | `CategoricalNB` + tipo × gravidade combinados, base completa | **Tinha um erro** (abaixo) |
| v2.2 | `CategoricalNB`, **sem óbitos hospitalares** | Atual |

## O erro encontrado na v2.1: óbitos rotulados como "não readmitido"

A base tem 1.334 internações (10%) em que o paciente **morreu no hospital**. Todas têm
`readmission_30d = 0`, porque quem morre não tem como ser readmitido. Com esses casos no
treino, o modelo aprende que gravidade extrema *reduz* o risco:

| Internação (*Inpatient*) | Mild | Moderate | Severe | Critical |
|---|---|---|---|---|
| Óbito hospitalar | 4% | 14% | 37% | **88%** |
| Readmissão, base completa | 25% | 29% | 36% | **6%** |
| Readmissão, só quem teve alta | 26% | 34% | 57% | **46%** |

Os óbitos só ocorrem em internações (*Inpatient*). Na v2.1, um paciente internado em estado
crítico recebia **18%** de risco, contra 67% em estado grave. A combinação tipo × gravidade,
que parecia o maior ganho da v2.1, estava aprendendo **quem morre**, não quem é readmitido.

**Correção:** `selecao_variaveis.carregar_base` exclui as internações com
`in_hospital_mortality = 1`. É o padrão em estudos de readmissão: a previsão é feita na alta,
então só faz sentido para quem recebe alta. Nenhum campo novo é necessário no formulário.

Sem os óbitos, a combinação tipo × gravidade deixa de ajudar (AUC 0,7382 contra 0,7389 sem
ela) e foi removida, deixando o modelo mais simples.

## Resultado no conjunto de teste

Split 80/20 estratificado, `random_state=42`. As versões 2.0 e 2.1 foram avaliadas na base
completa (2.643 registros) e a v2.2 só com internações que terminaram em alta (2.376 registros).
As acurácias são comparáveis apenas com o baseline de cada base.

| Métrica | v2.0 (GaussianNB) | v2.1 (tipo × gravidade) | **v2.2 (atual)** |
|---|---|---|---|
| Baseline "sempre não readmite" | 66,97% | 66,97% | 63,26% |
| Acurácia | 67,12% (+0,2) | 70,03% (+3,1) | **70,08% (+6,8)** |
| Acurácia balanceada | 0,6256 | 0,6346 | **0,6662** |
| Precisão macro | — | 0,6545 | **0,6759** |
| Recall macro | — | 0,6346 | **0,6662** |
| F1 macro | 0,6263 | 0,6401 | **0,6697** |
| AUC-ROC | 0,6855 | 0,7295 | **0,7485** |
| Precisão (readmissão) | 0,5023 | 0,5588 | **0,6047** |
| Recall (readmissão) | 0,4914 | 0,4410 | **0,5361** |
| Brier (erro das probabilidades; menor é melhor) | 0,2215 | 0,1904 | 0,1935 |

O Brier de "prever sempre a taxa média" é 0,2212 na base completa e 0,2324 sem óbitos. A v2.0
ficava **pior** que essa constante: suas probabilidades eram exageradas (quando dizia 93%, a
taxa real era 75%).

Matriz de confusão v2.2 `[[VN, FP], [FN, VP]]`: `[[1197, 306], [405, 468]]`.

## Comportamento das previsões (v2.0 → v2.2)

Paciente de 68 anos, Charlson 3, não é a primeira internação:

| | Mild | Moderate | Severe | Critical |
|---|---|---|---|---|
| Emergency | 53% → 62% | 75% → 71% | 93% → 87% | 86% → 86% |
| Inpatient | 17% → 55% | 35% → 65% | 70% → 83% | 52% → 83% |
| Outpatient | 23% → 50% | 45% → 60% | 78% → 79% | 62% → 79% |

- "Critical" nunca fica abaixo de "Severe".
- Charlson acima de 8 (que não existe na base) já não leva o risco a 100%, como acontecia na
  v2.0. O valor é limitado a 8, e o máximo previsto fica em torno de 89%.

Calibração da v2.2 no teste (risco previsto médio contra taxa real por faixa): até 20%: 11% / 14%;
20–40%: 30% / 32%; 40–60%: 50% / 44%; 60–80%: 68% / 61%; acima de 80%: 85% / 79%. O modelo
superestima um pouco os riscos mais altos, o que é típico do Naive Bayes.

## Como a variante foi escolhida

`experimentos_nb.py` compara as variantes **só no treino**, com validação cruzada de 5 folds
separados **por paciente** (`StratifiedGroupKFold`). A base tem 13.214 internações de 5.000
pacientes; sem agrupar, a mesma pessoa poderia estar em treino e validação. O teste não foi
usado na escolha. O script roda os dois cenários:

| Variante (limiar 0,5) | AUC com óbitos | **AUC sem óbitos** | Acurácia sem óbitos | Recall readm. sem óbitos |
|---|---|---|---|---|
| Sempre 0 (baseline) | — | — | 0,6327 | 0 |
| GaussianNB (v2.0) | 0,6869 | 0,7141 | 0,6797 | 0,5305 |
| GaussianNB + Yeo-Johnson | 0,6885 | 0,7154 | 0,6782 | 0,5285 |
| CategoricalNB + tipo × gravidade (v2.1) | **0,7266** | 0,7382 | 0,6988 | 0,5053 |
| **CategoricalNB (v2.2)** | 0,7050 | **0,7389** | 0,6973 | 0,5125 |
| v2.2 com priors 50/50 | 0,7050 | 0,7389 | 0,6729 | **0,6820** |

Com óbitos, a combinação tipo × gravidade parecia a melhor (0,7266). Sem óbitos, a vantagem
desaparece, o que confirma que ela vinha do artefato.

### As 5 variáveis continuam sendo a melhor escolha?

Teste exploratório, sem óbitos, com CategoricalNB e CV por paciente no treino:

- **Tirar** qualquer uma piora a AUC (0,739 com as 5). Sem gravidade: 0,698; sem Charlson:
  0,723; sem idade: 0,727; sem primeira internação: 0,733; sem tipo de atendimento: 0,734.
- **Acrescentar** uma variável não ajuda: creatinina 0,733; departamento 0,735;
  `revisit_count` 0,728; leucócitos 0,739. A melhor, tempo de internação, chega a 0,742 (+0,003),
  diferença que fica dentro da variação entre folds.

## Por que o CategoricalNB funciona melhor que o GaussianNB

O GaussianNB supõe que cada variável numérica segue uma curva normal dentro de cada classe.
No dado, a relação é em degraus: Charlson 0–2 dá ~23% de readmissão e Charlson ≥ 3 dá ~44%.
O CategoricalNB aprende a taxa de cada faixa diretamente, sem supor um formato de curva.
As outras três entradas já eram categorias.

## Desbalanceamento (63/37 sem óbitos)

Balancear as classes no Naive Bayes equivale a trocar o prior `P(classe)`, o que só desloca o
limiar de decisão. A AUC não muda (0,7389 nos dois casos) porque a ordem dos pacientes por
risco é a mesma. Com priors 50/50, o recall dos readmitidos sobe de 51% para 68% e a acurácia
cai de 69,7% para 67,3%.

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
| `encounter_type`, `disease_severity`, `first_admission_flag` | `OrdinalEncoder` |

## Reproduzir

```bash
cd ml
python experimentos_nb.py    # comparação com e sem óbitos (CV no treino, por paciente)
python treino_enxuto.py      # treina a v2.2, mostra métricas de teste e salva o .joblib
python selecao_variaveis.py  # análise estatística das 38 variáveis (sem óbitos)
```

## Limitações que continuam

- As 5 variáveis foram escolhidas na v2.0 consultando o conjunto de teste daquela base
  (ver `SELECAO_VARIAVEIS.md`). O teste exploratório acima, feito só no treino, confirma a
  escolha, mas as métricas ainda podem estar um pouco otimistas.
- O split final de teste é estratificado, não por paciente.
- O formulário aceita idade até 110 e Charlson até 15, mas a base vai até 90 e 8. Valores
  acima disso recebem o mesmo tratamento do maior valor visto.
- O dataset é sintético.
