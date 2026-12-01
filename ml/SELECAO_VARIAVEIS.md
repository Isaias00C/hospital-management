# Seleção de variáveis — modelo enxuto (v2.0)

> **Atualização (v2.2):** as mesmas 5 variáveis agora alimentam um `CategoricalNB`, e
> `carregar_base` exclui as internações com óbito hospitalar (que apareciam como "não
> readmitido"). Os números abaixo são da v2.0, **com** óbitos. Ao rodar
> `selecao_variaveis.py` hoje, as saídas em `saida_selecao/` já vêm sem óbitos: idade,
> Charlson e gravidade ficam no topo do ranking. Sem óbitos, tirar qualquer uma das 5
> variáveis piora a AUC, e acrescentar outra não melhora. Métricas atuais em
> [MELHORIA_MODELO.md](MELHORIA_MODELO.md). A matriz de confusão da v2.0 foi reproduzida:
> `[[1345, 425], [444, 429]]`.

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
   AUC-ROC em validação cruzada de 5 folds **no treino**. O script atual escolhe o número de variáveis pela validação cruzada e usa o teste uma vez ao final. O registro histórico abaixo foi produzido antes dessa correção.
4. **Treino final** (`treino_enxuto.py`): mesmo pipeline do notebook 02
   (imputação + StandardScaler/OneHot → GaussianNB), salvo em `backend/model/modelo_nb.joblib`.

## Por que 5 variáveis

A AUC registrada no teste sobe até a 5ª variável (0,6855) e depois só oscila ou cai (0,6787 com 16). Essa comparação entre tamanhos de conjunto usou o teste para orientar a escolha histórica de cinco variáveis; portanto, a estimativa pode estar otimista.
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

## Pendências de reprodução

- A execução histórica de `selecao_forward.py` inspecionava a AUC do conjunto de teste para cada quantidade de variáveis e usou essa curva para justificar cinco entradas. O código foi corrigido para escolher a quantidade por validação cruzada no treino e consultar o teste apenas após a escolha. O `.joblib` distribuído não foi retreinado com essa correção, pois os CSVs não estão no repositório. As métricas v2.0 registradas acima devem ser lidas com essa ressalva.
- Acurácia de 67,12%, F1 macro de 0,6263 e AUC-ROC de 0,6855 são valores do relatório anterior. Não há predições de teste nem CSVs para recalculá-los. Precisão, recall e matriz de confusão da v2.0 não foram preservados; não devem ser inferidos do modelo serializado.
- A matriz `[[1017, 753], [298, 575]]` e as 83 colunas codificadas referem-se ao notebook executado da versão anterior. O artefato atual tem cinco entradas e 11 colunas codificadas. A comparação entre os dois requer reexecutar as respectivas versões com os mesmos dados e partições.
- O contrato da API aceita Charlson inteiro de 0 a 15. Antes de novo treino ou uso com registros reais, confira a distribuição e o tipo do campo nos CSVs originais; valores fracionários seriam rejeitados pelo contrato atual.
- A exploração tem saídas de contagem divergentes e trechos que não localizam Charlson/IMC, apesar de outras células exibirem `baseline_charlson_comorbidity_index` e `baseline_bmi`. O notebook de treino executado também mantém uma saída antiga com erro e o notebook da versão ampla exporta para um caminho relativo diferente conforme a pasta de execução. Reexecute os notebooks em ordem, com diretórios explícitos, e confira o artefato produzido antes de substituir o arquivo servido pela API.
- Com os dados novamente disponíveis, avalie calibração das probabilidades e faça partição por paciente para impedir que internações da mesma pessoa apareçam em treino e teste. Refaça seleção e métricas finais em um conjunto de teste que não oriente escolhas do modelo.
