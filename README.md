# HospPredict

Protótipo acadêmico do IFCE para demonstrar a classificação de readmissão hospitalar em até 30 dias. O frontend React/Vite coleta **cinco informações fictícias**, envia à API FastAPI e apresenta a saída de um pipeline `ColumnTransformer` + `CategoricalNB` salvo em `backend/model/modelo_nb.joblib`.

O resultado é uma demonstração com dados sintéticos do [Hospital Management Data](https://www.kaggle.com/datasets/deeplumiere/hospital-management-data). Não houve validação clínica externa; a estimativa não deve orientar decisões de saúde.

## Versão entregue

| Parte | Estado |
| --- | --- |
| Frontend | Formulário de cinco campos, casos fictícios, resultado, impressão e temas claro/escuro |
| API | `POST /api/v1/predict/readmission-30d`, `GET /health`, `GET /ready` |
| Modelo | Artefato v2.2 (CategoricalNB) com cinco entradas, treinado só com internações que terminaram em alta |

As cinco entradas são idade, índice de Charlson, tipo de atendimento, gravidade do quadro e primeira internação. A API converte dois nomes para os usados pelo modelo: `charlson_comorbidity_index` vira `baseline_charlson_comorbidity_index`; `is_first_admission` vira `first_admission_flag` (0/1). A [descrição do contrato atual](CONTRATO.md) traz valores e resposta. Os documentos antigos de 38 variáveis ficam como histórico e **não descrevem a API v2.0**.

O modelo é treinado só com internações em que o paciente recebeu alta. Óbitos hospitalares (10% da base) apareciam como "não readmitido" e faziam o modelo tratar quadros críticos como de baixo risco.

No conjunto de teste (2.376 internações), a v2.2 tem acurácia de 70,08% (contra 63,26% de quem sempre responde "não readmite"), acurácia balanceada de 66,62%, precisão macro de 0,6759, recall macro de 0,6662, F1 macro de 0,6697, AUC-ROC de 0,7485 e matriz de confusão `[[1197, 306], [405, 468]]`. O relatório de [melhoria do modelo](ml/MELHORIA_MODELO.md) compara as versões 2.0, 2.1 e 2.2 e explica cada escolha. A seleção das cinco variáveis está em [seleção de variáveis](ml/SELECAO_VARIAVEIS.md).

## Rodar e verificar

```powershell
cd backend
uv sync --locked
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Em outro terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Abra `http://127.0.0.1:5173/`. A API pode ser consultada sem a interface:

```powershell
curl.exe -i http://127.0.0.1:8000/health
curl.exe -i http://127.0.0.1:8000/ready
```

`/health` responde se o servidor está em execução e informa `model_loaded`. `/ready` responde HTTP 200 quando o artefato está pronto para prever e HTTP 503 quando ele não carregou. Em produção, substitua `http://127.0.0.1:8000` pela URL HTTPS do serviço no Render. Consulte [DEPLOY.md](DEPLOY.md) para configuração do Vercel e Render.

## Testes e reprodução

```powershell
cd frontend
npm run build
cd ../backend
uv run pytest
```

Os testes incluem uma previsão sintética pelo endpoint com o `.joblib` versionado. Os CSVs de `ml/data/` não estão no repositório; veja [pendências de reprodução](ml/SELECAO_VARIAVEIS.md#pendências-de-reprodução) antes de apresentar novas métricas ou retreinar o modelo.
