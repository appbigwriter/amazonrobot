# Worker Platform — S21 — caminho do documento Product Type Definition

## Escopo

Garantir que URL pré-autorizada de schema Amazon aponte para um objeto, não
apenas para a raiz de um host permitido.

## Implementado

- URL HTTPS Amazon sem path ou com path `/` agora é rejeitada;
- validações existentes de host, porta, credenciais, fragmento e query
  permanecem;
- nenhum download é feito para URL sem objeto;
- teste MockTransport cobre raiz e host sem barra.

## Arquivos

- `src/team_amazon/amazon_schema.py`
- `tests/test_amazon_schema.py`

## Verificação

- `python -m pytest tests/test_amazon_schema.py -q` — 23 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_schema.py` — OK.
- `git diff --check` — OK.

## Pendências

- Allowlist de hosts Amazon continua explícita; nenhum host novo é inferido.
