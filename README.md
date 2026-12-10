# Team Amazon

Sistema de operação Amazon com dashboard, diagnóstico assistido, leitura de listings e propostas revisáveis.

## Execução local

Requisitos: Python 3.12+, Node.js 22 e acesso ao PostgreSQL configurado no `.env` da raiz.

```powershell
.\run.ps1
```

O comando instala dependências, compila o frontend, aplica a migração aditiva em `custom_amazonrobot` e inicia o servidor em `http://127.0.0.1:8000`.

Use um token de acesso configurado em `AUTHORITY_ADMIN_TOKEN`, `AUTHORITY_OPERATOR_TOKEN` ou `AUTHORITY_VIEWER_TOKEN` no campo de entrada do dashboard. Consulte o valor apenas no seu arquivo local; não publique tokens em chats, commits ou screenshots.

Para reiniciar sem reinstalar nem recompilar:

```powershell
.\run.ps1 -SkipInstall -SkipBuild
```

## Configuração

As credenciais permanecem no backend. `.env` é ignorado pelo Git e pelo Docker.

- `DATABASE_URL`: conexão PostgreSQL usada pelo servidor.
- `CONTROL_TOWER_SCHEMA_NAME`: `custom_amazonrobot`.
- `CONTROL_TOWER_PROJECT_ID`: identificador da operação.
- `AMAZON_SP_API_CLIENT_ID`, `AMAZON_SP_API_CLIENT_SECRET`, `AMAZON_SP_API_REFRESH_TOKEN`: autorização Amazon.
- `AMAZON_SP_API_SELLER_ID`, `AMAZON_MARKETPLACE_ID`, `AMAZON_SP_API_ENDPOINT`: conta e região autorizadas.
- `AUTHORITY_*_TOKEN`: tokens de acesso por papel, nunca incluídos no bundle do navegador.
- `OPENAI_API_KEY`: geração de rascunhos editoriais.
- `OPENAI_MODEL`: opcional; geração de listing usa `gpt-4.1-mini` por padrão.
- `TEAM_AMAZON_AGENT_LLM_ENABLED`: opcional (`true`); habilita enriquecimento LLM nos jobs do worker. Sem essa flag, jobs continuam determinísticos e sem custo externo.
- `TEAM_AMAZON_AGENT_PROVIDER`: opcional (`deterministic` ou `openai`); seleciona explicitamente o provedor dos jobs. `openai` sem credencial fica registrado como `missing_credentials` e preserva o resultado determinístico.
- `TEAM_AMAZON_LLM_INPUT_USD_PER_1K` e `TEAM_AMAZON_LLM_OUTPUT_USD_PER_1K`: opcionais; tarifas explícitas do modelo em USD por 1.000 tokens. O ledger só estima custo quando ambas estão configuradas e o provedor retorna `input_tokens`/`output_tokens`; caso contrário mantém custo `unknown`.
- `AMAZON_SP_API_REPORTS_ENABLED=true`: opt-in para o worker daemon executar sincronização periódica de Reports com checkpoint; `TEAM_AMAZON_REPORT_SYNC_INTERVAL_SECONDS` controla o intervalo (mínimo 30 s, padrão 900 s).
  Configure também `AMAZON_SP_API_REPORT_TYPE` (por exemplo, `GET_MERCHANT_LISTINGS_ALL_DATA`); sem um tipo a Amazon pode rejeitar a listagem com HTTP 400.
- `AMAZON_SP_API_CATALOG_PRICING_ENABLED=true`: opt-in para o worker consultar Catalog e Product Pricing dos ASINs persistidos; `TEAM_AMAZON_CATALOG_PRICING_SYNC_INTERVAL_SECONDS` controla o intervalo (mínimo 120 s, padrão 1.800 s) e `TEAM_AMAZON_CATALOG_PRICING_MAX_ITEMS` limita ASINs por contexto. A mesma leitura pode ser disparada manualmente por `POST /api/catalog-pricing/sync`.
  As flags individuais `AMAZON_SP_API_CATALOG_ENABLED` e `AMAZON_SP_API_PRICING_ENABLED`, quando presentes, podem restringir cada fonte; quando ausentes, a flag combinada habilita ambas.
- `python scripts/verify_amazon_integrations.py`: sondagem redigida, somente leitura, dos conectores configurados. Para um diagnóstico pontual sem editar o `.env`, acrescente `--enable-catalog`, `--enable-pricing`, `--enable-reports` e `--report-type GET_MERCHANT_LISTINGS_ALL_DATA`; essas opções não habilitam nenhuma escrita externa.
- O worker grava heartbeat em `TEAM_AMAZON_WORKER_HEARTBEAT_PATH` (padrão `/tmp/team-amazon-worker.heartbeat`); o Compose valida a atividade com `python -m team_amazon.worker --healthcheck`.

O acesso direto pelo PostgreSQL não exige expor tabelas a usuários anônimos da Data API.

## Container / EasyPanel

O Dockerfile compila o dashboard e o serve pelo backend na porta 8000. Configure as variáveis no serviço da aplicação, sem incorporá-las à imagem.

```sh
docker build -t team-amazon .
docker run --rm --env-file .env team-amazon python -m team_amazon.persistence migrate
docker run --env-file .env -p 8000:8000 team-amazon
```

Use domínio HTTPS no servidor. O container precisa alcançar o endereço de banco definido em `DATABASE_URL`.

Para operação contínua com processamento de jobs fora da thread HTTP, use o compose de produção local:

```sh
# O .env é carregado literalmente pelo serviço; não deixe o Compose usar o
# mesmo arquivo como arquivo de interpolação (tokens JWT podem conter `$`).
COMPOSE_DISABLE_ENV_FILE=1 docker compose -f compose.team-amazon.yml up -d --build
```

No PowerShell:

```powershell
.\scripts\compose.ps1 -f compose.team-amazon.yml up -d --build
```

Em Linux/macOS, use `./scripts/compose.sh -f compose.team-amazon.yml up -d --build`.

Essa variável só desativa a interpolação automática do `.env`; o `env_file` do
serviço continua carregando o arquivo com `format: raw`, preservando os valores
literalmente e sem colocá-los na imagem.

Ele cria serviços separados para a API e para o worker persistente (`team_amazon.worker`). O worker descobre contextos ativos em `operation_contexts`, reivindica jobs com `FOR UPDATE SKIP LOCKED` e respeita a barreira global de pausa.

Exportações autorizadas podem ser baixadas em JSON, CSV, XLSX, HTML ou PDF por `GET /api/exports/{id}/download?format=<formato>`; o servidor valida contexto, checksum e expiração antes de renderizar.

Antes do Deploy no Easypanel, execute no console do serviço (sem revelar valores):

```sh
python -m team_amazon.preflight
```

O comando retorna apenas nomes de variáveis ausentes e o estado `ready_read_only`, `ready_read_write_blocked` ou `ready_controlled_write`.

## Verificação e acompanhamento

Instale as dependências de desenvolvimento para executar os testes:

```sh
python -m pip install -r requirements-dev.txt
```

```sh
python -m pytest -q
cd app/web
npm test -- --run
npm run build
```

O plano contém 192 stories; elas só são aceitas mediante verificação dos critérios, independentemente do estado dos agentes. Consulte `_reversa_sdd/implementation/STORY_STATUS.md`, os relatórios de revisão e as specs em `_reversa_sdd/sdd`.

O workflow `.github/workflows/ci.yml` verifica o backend sem banco externo e o build/testes do frontend. Testes marcados `integration` são executados localmente contra o banco configurado; não exigem expor credenciais no CI.

Importação consulta a Amazon; publicação de listings e mudanças em campanhas exigem implementação e autorização próprias. Rascunhos de IA precisam de revisão de fatos, categoria e marketplace antes de uso.
