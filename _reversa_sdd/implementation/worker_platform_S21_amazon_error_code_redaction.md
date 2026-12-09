# Worker Platform — S21 — códigos de erro Amazon na API

## Escopo

Impedir que códigos arbitrários vindos de um provider Amazon sejam refletidos
em resposta HTTP ou auditoria.

## Implementado

- adiciona sanitização de códigos para alfanumérico, `_`, `:` e `-`, até 100
  caracteres;
- handler global usa `amazon_request_failed` para código inválido;
- importação usa `amazon_import_failed` e categoria usa
  `amazon_category_requirements_failed` como fallbacks específicos;
- o código sanitizado é aplicado antes de relançar a exceção, mantendo resposta
  e auditoria coerentes;
- teste mockado confirma que `token=super-secret` não aparece na resposta nem
  no evento de auditoria.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_amazon_import_api.py`

## Verificação

- `python -m pytest tests/test_amazon_import_api.py tests/test_category_requirements_api.py tests/test_integration_status_api.py -q` — 13 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_import_api.py tests/test_category_requirements_api.py tests/test_integration_status_api.py` — OK.
- `git diff --check` — OK.

## Pendências

- Códigos válidos continuam visíveis para diagnóstico operacional; mensagens
  e payloads de credenciais não são propagados.
