# Contrato vigente — HospPredict v2.0

`POST /api/v1/predict/readmission-30d` recebe cinco campos obrigatórios. Campos extras e valores inválidos recebem HTTP 422.

| Campo | Tipo | Valores |
| --- | --- | --- |
| `age` | inteiro | 0 a 110 |
| `charlson_comorbidity_index` | inteiro | 0 a 15 |
| `encounter_type` | texto | `Emergency`, `Inpatient`, `Outpatient` |
| `disease_severity` | texto | `Mild`, `Moderate`, `Severe`, `Critical` |
| `is_first_admission` | booleano | `true`, `false` |

Exemplo:

```json
{"age":72,"charlson_comorbidity_index":3,"encounter_type":"Emergency","disease_severity":"Moderate","is_first_admission":false}
```

A API renomeia `charlson_comorbidity_index` para `baseline_charlson_comorbidity_index` e transforma `is_first_admission` em `first_admission_flag` (0/1). O artefato recebe as colunas nessa ordem: idade, Charlson, tipo de atendimento, gravidade e primeira internação. O pipeline atual produz 11 colunas após pré-processamento. No carregamento, a API verifica nomes, ordem e classes do artefato.

Resposta HTTP 200, com probabilidades ilustrativas:

```json
{
  "predicted_class": 1,
  "class_label": "Alto Risco",
  "probabilities": {"0": 0.26, "1": 0.74},
  "risk_score_percent": 74,
  "recommendation": "O protótipo classificou esta entrada como alto risco de readmissão em até 30 dias. A estimativa foi produzida para demonstração acadêmica e não define acompanhamento ou tratamento.",
  "model_version": "2.0"
}
```

A classe é 1 se a probabilidade do modelo para readmissão for pelo menos 0,5. `GET /health` informa se o processo responde e se o modelo foi carregado. `GET /ready` responde HTTP 200 somente com modelo carregado; caso contrário responde HTTP 503. A predição também responde HTTP 503 quando o modelo está indisponível.

Os contratos de 38 campos em `ml/CONTRATO.md` e `CONTRATO_INTEGRACAO.md` são históricos. O resultado é uma demonstração com dados sintéticos, sem validação clínica externa.
