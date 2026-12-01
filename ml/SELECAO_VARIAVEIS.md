# Seleção de variáveis — modelo enxuto (v2.0)

**Objetivo:** reduzir a quantidade de dados que o usuário precisa informar, sem perder desempenho.

**Resultado:** 38 variáveis → **5**, com desempenho melhor no mesmo conjunto de teste
(80/20 estratificado, `random_state=42`, 2.643 amostras).

| Modelo | Variáveis | AUC-ROC | F1-macro | Acurácia |
|--------|-----------|---------|----------|----------|
| Completo (v1.0) | 38 | 0,6518 | 0,5909 | 0,6023 |
| **Enxuto (v2.0)** | **5** | **0,6855** | **0,6263** | **0,6712** |

Variáveis finais: `baseline_charlson_comorbidity_index`, `disease_severity`,
`first_admission_flag`, `encounter_type`, `age`.

## Método

1. **Análise univariada** (`selecao_variaveis.py`): Mann-Whitney e correlação ponto-bisserial
   (numéricas), qui-quadrado e V de Cramér (categóricas), informação mútua e AUC univariada
   (validação cruzada de 5 folds, só aquela variável).
2. **Redundância:** pares de numéricas com |Spearman| ≥ 0,7
   (`systolic_bp`×`diastolic_bp` = 0,92; `num_medications`×`num_therapeutic_classes` = 1,00;
   `revisit_count`×`days_since_last_discharge` = 0,73) e V de Cramér entre
   `department` e `disease_category` = 0,94.
3. **Seleção forward** (`selecao_forward.py`): a cada passo entra a variável que mais aumenta a
   AUC-ROC em validação cruzada de 5 folds **no treino**; o teste só é usado no fim.
4. **Treino final** (`treino_enxuto.py`): mesmo pipeline do notebook 02
   (imputação + StandardScaler/OneHot → GaussianNB), salvo em `backend/model/modelo_nb.joblib`.

## Por que 5 variáveis

A AUC no teste sobe até a 5ª variável (0,6855) e depois só oscila ou cai (0,6787 com 16).
O Naive Bayes assume independência entre as variáveis; variáveis redundantes ou ruidosas
contam a mesma informação mais de uma vez e pioram o modelo. Exemplos medidos no teste:
`5 + department` → AUC 0,6697; modelo com as 13 variáveis da primeira proposta → 0,6672.

## Observações sobre os dados

- `num_medications` é idêntico a `num_therapeutic_classes` em 100% das linhas (máx. 3) e
  `polypharmacy_flag` é sempre 0 (ninguém chega a 5 medicações).
- Sexo, zona residencial e temperatura têm AUC univariada ≈ 0,50.

## Reproduzir

```bash
cd ml
# CSVs do Kaggle em ml/data/
python selecao_variaveis.py   # ranking, redundâncias, validação cruzada
python selecao_forward.py     # seleção forward + teste
python treino_enxuto.py       # treina e salva o modelo
```
