# Worker Platform — S21 — avanço de cursor Amazon

## Escopo

Evitar loop de retomada quando uma página Amazon devolve o mesmo cursor já
consumido.

## Implementado

- importador compara `nextToken` retornado com o cursor de entrada;
- cursor repetido falha com `amazon_cursor_not_advanced`;
- checkpoint fica `failed`, preserva o cursor e mantém `items_seen` anterior;
- provider mockado cobre a página estagnada e o contrato de erro.

## Arquivos

- `src/team_amazon/api_service.py`
- `tests/test_amazon_import_resumption.py`

## Verificação

- `python -m pytest tests/test_amazon_import_resumption.py tests/test_amazon_import_api.py -q` — 12 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_import_resumption.py tests/test_amazon_import_api.py` — OK.
- `git diff --check` — OK.

## Pendências

- Backoff de rate limit permanece dependente de capacidade externa; o cursor
  estagnado não é automaticamente repetido.
