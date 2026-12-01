# Backend — HospPredict

API FastAPI que carrega o pipeline `backend/model/modelo_nb.joblib` na inicialização. O carregamento valida os cinco nomes de entrada, sua ordem, as classes 0/1 e a disponibilidade de `predict_proba`. Se o artefato for incompatível, as rotas de diagnóstico continuam disponíveis e a predição retorna HTTP 503.

O [contrato v2.0](../CONTRATO.md) descreve os cinco campos, valores e resposta.

| Rota | Uso |
| --- | --- |
| `GET /health` | Processo ativo; o corpo informa `model_loaded` |
| `GET /ready` | HTTP 200 com modelo carregado; HTTP 503 caso contrário |
| `POST /api/v1/predict/readmission-30d` | Predição com cinco campos; HTTP 422 para entrada inválida |
| `GET /docs` | Documentação interativa da API |

## Rodar e testar

```powershell
cd backend
uv sync --locked
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Em outro terminal:

```powershell
cd backend
uv run pytest -q
curl.exe -i http://127.0.0.1:8000/health
curl.exe -i http://127.0.0.1:8000/ready
```

O teste `tests/test_real_model.py` executa uma predição com o artefato distribuído e verifica a rejeição de uma assinatura incompatível. Os demais testes usam um modelo fictício para testar o contrato e as rotas. Os arquivos CSV originais não estão no repositório, então as métricas históricas não são reproduzidas nessa suíte.
