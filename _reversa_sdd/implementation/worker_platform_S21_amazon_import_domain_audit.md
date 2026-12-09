# Worker Platform — S21 — auditoria de falhas de validação na importação Amazon

## Escopo

Garantir que falhas de domínio produzidas pela validação do provider sejam
registradas no mesmo evento de auditoria das falhas de transporte Amazon.

## Implementado

- rota `POST /api/amazon/import` agora audita `DomainError` com resultado
  `failed`;
- código é sanitizado e mantém o status HTTP definido pelo handler de domínio;
- contexto, restart e código seguro são os únicos metadados registrados;
- teste mockado cobre `amazon_invalid_page` sem chamada externa.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_amazon_import_api.py`

## Verificação

- `python -m pytest tests/test_amazon_import_api.py tests/test_amazon_import_resumption.py -q` — 11 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_import_api.py tests/test_amazon_import_resumption.py` — OK.
- `git diff --check` — OK.

## Pendências

- Falhas de persistência e provider real continuam condicionadas ao ambiente
  PostgreSQL/Amazon autorizado; o teste usa backend/provider mockados.
