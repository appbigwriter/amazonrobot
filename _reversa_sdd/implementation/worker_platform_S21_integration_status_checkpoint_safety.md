# Worker Platform — S21 — segurança do progresso de integração Amazon

## Escopo

Endurecer a representação HTTP do checkpoint Amazon no endpoint de status,
sem expor cursor nem tratar dados persistidos corrompidos como progresso válido.

## Implementado

- aceita somente estados `partial`, `failed` e `completed`;
- estado desconhecido com checkpoint presente retorna `sync_failed`;
- `items_seen` negativo, booleano ou não inteiro retorna zero;
- `has_more` só é verdadeiro para estados retomáveis com cursor textual não
  vazio;
- adiciona contrato API com checkpoint malformado e mantém auditoria segura.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_integration_status_api.py`

## Verificação

- `python -m pytest tests/test_integration_status_api.py -q` — 6 passed.
- `python -m compileall -q src/team_amazon tests/test_integration_status_api.py` — OK.
- `git diff --check` — OK.

## Pendências

- A saúde da conexão segue representando o banco local; nenhuma chamada
  Amazon é feita pelo endpoint de status.
