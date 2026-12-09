# Worker Platform — S21 — status Listings Items Amazon

## Escopo

Endurecer a validação de status retornado pelo conector Listings Items.

## Implementado

- status textual precisa conter caracteres não brancos;
- cada status de lista também precisa ser textual e não vazio;
- respostas com `' '` ou `[' ']` agora falham com
  `amazon_invalid_status`;
- nenhum conteúdo inválido alcança importação ou diagnóstico.

## Arquivos

- `src/team_amazon/amazon_read.py`
- `tests/test_amazon_read.py`

## Verificação

- `python -m pytest tests/test_amazon_read.py tests/test_amazon_schema.py -q` — 60 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_read.py tests/test_amazon_schema.py` — OK.
- `git diff --check` — OK.

## Pendências

- A enumeração semântica dos status oficiais continua dependente do contrato
  Amazon vigente; este guard trata apenas formato vazio/inválido.
