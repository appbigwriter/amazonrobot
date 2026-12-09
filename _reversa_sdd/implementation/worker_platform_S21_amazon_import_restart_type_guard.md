# Worker Platform — S21 — tipo do restart Amazon

## Escopo

Garantir que chamadas internas do importador usem `restart` booleano explícito.

## Implementado

- `import_amazon` rejeita `restart` não booleano com `restart_invalid`;
- rejeição ocorre antes de ler configuração, checkpoint ou criar provider;
- contrato HTTP continua validado pelo modelo FastAPI;
- teste cobre valor textual acidental e ausência de efeitos no backend.

## Arquivos

- `src/team_amazon/api_service.py`
- `tests/test_amazon_import_resumption.py`

## Verificação

- `python -m pytest tests/test_amazon_import_resumption.py tests/test_amazon_import_api.py -q` — 14 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_import_resumption.py tests/test_amazon_import_api.py` — OK.
- `git diff --check` — OK.

## Pendências

- A API pública segue aceitando somente boolean via schema Pydantic.
