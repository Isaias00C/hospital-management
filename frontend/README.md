# Frontend — HospPredict

Interface React/Vite para testar, com dados fictícios, um classificador acadêmico de readmissão em até 30 dias. O [contrato atual](../CONTRATO.md) tem cinco campos.

## Interface

- Página única com formulário, três casos de exemplo, resultado e explicação da metodologia.
- Tema claro ou escuro: usa a preferência do sistema inicialmente; a escolha manual é salva no navegador.
- Validação perto dos campos, estado de processamento e opção de tentar novamente sem perder os dados quando a consulta falha.
- Resultado com probabilidade estimada e contexto acadêmico, sem recomendação de conduta clínica.
- A interface não mostra disponibilidade da API. Para diagnóstico técnico, use `/health` e `/ready` diretamente no backend.

As skills locais de design, diretrizes web e React podem ser usadas para revisar mudanças na interface.

## Desenvolvimento

```powershell
cd frontend
npm ci
npm run dev
npm run build
```

Inicie também a API conforme [backend/README.md](../backend/README.md). Em desenvolvimento, o Vite encaminha `/api` para `http://127.0.0.1:8000`. Para usar outro backend, configure `VITE_API_URL` em `frontend/.env` antes de iniciar o Vite. Em produção, defina essa variável antes do build e permita a origem do frontend em `CORS_ORIGINS` no backend.
