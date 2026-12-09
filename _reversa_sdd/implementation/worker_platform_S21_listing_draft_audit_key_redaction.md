# Worker Platform — S21 — chave de auditoria do rascunho Amazon

## Escopo

Evitar que a chave de idempotência do rascunho seja persistida em claro no
evento de auditoria.

## Implementado

- sucesso e falhas do listing draft agora registram `idempotency_key_hash`;
- hash usa SHA-256 UTF-8 e mantém correlação determinística;
- chave original e conteúdo do rascunho não aparecem no evento;
- testes verificam digest e ausência da chave em sucesso/falha.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_listing_draft_api.py`

## Verificação

- `python -m pytest tests/test_listing_draft_api.py tests/test_listing_actions.py -q` — 12 passed.
- `python -m compileall -q src/team_amazon tests/test_listing_draft_api.py tests/test_listing_actions.py` — OK.
- `git diff --check` — OK.

## Pendências

- A chave original continua sendo usada apenas para idempotência no serviço;
  não é exportada pela auditoria HTTP.
