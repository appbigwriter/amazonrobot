# Persistência PostgreSQL — fechamento vertical

## Entrega

- `src/team_amazon/persistence.py`: adapter `PostgresPersistence` com conexão
  `psycopg`, context manager, health check, migração explícita e CRUD contextual.
- `src/team_amazon/migrations/001_custom_amazonrobot.sql`: migração idempotente
  empacotada; cópia fonte mantida em `_reversa_sdd/sql/`.
- `tests/test_persistence.py`: roundtrip real identificado por operation id
  efêmero, idempotência, version conflict, RLS/context isolation e parent-case
  isolation.

## Contrato para API

Cada chamada de persistência exige `operation_id`, `account_id` e
`marketplace_id`. A API deve encaminhar o contexto completo, não somente
`operation_id`.

Métodos: `create/get/list/update/archive_product`,
`create/get/list/update_case`, `create/list/update_task`,
`create/list_evidences`, `create/list/approve_proposal` e
`append/list_audit`. Produtos carregam `asin`, `sku`, `currency`, `attributes`
e `observed`.

`migrate` não é executado no import/startup: somente o comando explícito
`python -m team_amazon.persistence migrate`. `health` executa apenas `SELECT 1`.

## Segurança e escopo

- Schema exclusivo `custom_amazonrobot`.
- RLS habilitado e forçado nas tabelas geridas; `schema_migrations` também tem
  RLS habilitado.
- Políticas exigem as três variáveis `SET LOCAL app.*`.
- Predicados explícitos de operação/conta/marketplace permanecem nas queries,
  protegendo também contra papéis com bypass de RLS.
- Nenhum grant `anon`/público é criado nas tabelas geridas.
- Migração não revoga privilégios das tabelas preexistentes do schema; revoga
  apenas nas tabelas geridas.

## Verificação exata

```text
python -m pytest -q tests/test_persistence.py
1 passed in 6.38s

python -m compileall -q src/team_amazon tests
OK

python -m team_amazon.persistence health
{"status": "ok"}

python -m team_amazon.persistence migrate
{"status": "migrated", "versions": ["001_custom_amazonrobot.sql"]}
```

Não foram impressos DSN, tokens ou qualquer valor do `.env`.
