# Worker Platform — S21 Amazon import failure audit

## Escopo

Auditoria de falhas no endpoint read-only `POST /api/amazon/import`. Provider
e banco reais não são chamados nesta validação.

## Implementado

- `AmazonReadError` durante importação gera evento
  `amazon:listings-import` com `result=failed`.
- Metadata contém apenas `restart` e `error_code` sanitizado.
- A resposta HTTP continua 502 pelo handler global, sem expor status interno,
  mensagem ou credenciais.
- Falhas de contexto continuam bloqueadas antes de chamar o serviço.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_amazon_import_api.py`

## Verificação

- `python -m pytest -q tests/test_amazon_import_api.py tests/test_integration_status_api.py tests/test_amazon_import_resumption.py tests/test_amazon_read.py tests/test_amazon_schema.py` — 61 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

O importador segue sem mutações Amazon; disponibilidade real e credenciais
continuam dependências externas autorizadas.
