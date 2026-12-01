# Backend

API em **FastAPI** que recebe os dados do formulário, executa o modelo de machine learning (Naive Bayes, readmissão hospitalar em 30 dias) e devolve a predição ao frontend.

## Responsabilidades

- Validar a entrada com Pydantic (tipos, limites e valores permitidos).
- Converter os campos do formulário para o formato do modelo (renomear campos e criar a flag de primeira internação).
- Carregar o modelo **uma única vez**, na inicialização, e reutilizá-lo nas requisições.
- Configurar o CORS para aceitar requisições do frontend.

## Estrutura

```
backend/
├── app/
│   ├── main.py       # app FastAPI, CORS, lifespan (carrega o modelo) e rotas
│   ├── config.py     # configurações (.env): CORS, caminho do modelo
│   ├── schemas.py    # modelos Pydantic de entrada e saída
│   └── ml.py         # feature engineering + predict()
├── model/
│   └── modelo_nb.joblib   # pipeline exportado pela pasta ml/
├── tests/            # pytest (usam um modelo fictício, não precisam do .joblib)
├── pyproject.toml    # dependências (uv)
└── README.md
```

## Endpoints

| Método | Rota                                | Descrição                                   |
|--------|-------------------------------------|---------------------------------------------|
| GET    | `/health`                           | Status da API e se o modelo foi carregado   |
| POST   | `/api/v1/predict/readmission-30d`   | Recebe os campos do formulário e prediz     |

### Entrada (`POST /api/v1/predict/readmission-30d`)

5 campos, todos obrigatórios (modelo enxuto v2.0, ver `ml/SELECAO_VARIAVEIS.md`). Valores inválidos retornam `422`.

```json
{
  "age": 72,
  "charlson_comorbidity_index": 3,
  "encounter_type": "Emergency",
  "disease_severity": "Moderate",
  "is_first_admission": false
}
```

| Campo | Tipo | Valores aceitos |
|-------|------|-----------------|
| `age` | inteiro | 0–110 |
| `charlson_comorbidity_index` | inteiro | 0–15 |
| `encounter_type` | texto | `Emergency`, `Inpatient`, `Outpatient` |
| `disease_severity` | texto | `Mild`, `Moderate`, `Severe`, `Critical` |
| `is_first_admission` | booleano | `true`, `false` |

- Campos fora do contrato (inclusive os do formulário antigo, como `bmi` ou `department`) são rejeitados com `422`.
- O backend renomeia `charlson_comorbidity_index` → `baseline_charlson_comorbidity_index` e converte `is_first_admission` na flag `first_admission_flag` (0/1) usada no treino.

### Saída

```json
{
  "predicted_class": 1,
  "class_label": "Alto Risco",
  "probabilities": { "0": 0.26, "1": 0.74 },
  "risk_score_percent": 74,
  "recommendation": "ALTO RISCO: Agendar follow-up em 7 dias + ...",
  "model_version": "1.0"
}
```

Classe 1 quando `P(readmissão) >= 0.5`. Se o modelo não estiver carregado, a predição responde `503` e `/health` retorna `status: "degraded"`.

## Como rodar localmente

```bash
cd backend
uv sync
uv run fastapi dev app/main.py     # ou: uv run uvicorn app.main:app --reload
```

Documentação interativa em `http://localhost:8000/docs`.

### Testes

```bash
uv run pytest
```

## Configuração (`.env`, não versionado)

| Variável       | Padrão                                          | Descrição                          |
|----------------|-------------------------------------------------|------------------------------------|
| `CORS_ORIGINS` | `http://localhost:3000,http://localhost:5173`   | Origens do frontend, separadas por vírgula |
| `MODEL_PATH`   | `model/modelo_nb.joblib`                        | Caminho do modelo                  |
| `MODEL_VERSION`| `1.0`                                           | Versão devolvida na resposta       |

## Observações

- **Versões fixas:** o `.joblib` só carrega com a mesma versão do scikit-learn usada no treino. O `pyproject.toml` fixa `scikit-learn==1.9.1`, `pandas==3.1.1` e `numpy==2.5.5`, iguais aos de `ml/requirements.txt`.
- **Paridade com o treino:** `los_category` usa os mesmos bins do notebook (`[0, 1, 3, 7, 60]`). `length_of_stay_days = 0` vira `NaN`, como no treino, e o imputer do pipeline preenche.
- **Ordem das colunas:** vem de `feature_names_in_` do pipeline carregado; se o modelo for retreinado com outras colunas, o backend acompanha.
- O arquivo `model/modelo_nb.joblib` é pequeno (Naive Bayes) e pode ser versionado.
