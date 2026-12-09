# Worker Platform — S21 Amazon import API audit

## Escopo

Contrato HTTP do importador read-only Amazon, ligado à retomada de
sincronização e progresso de fonte. A implementação não realiza chamadas
externas por si só; os testes usam um backend mockado.

## Implementado

- `POST /api/amazon/import` reaplica autorização de importação no contexto
  recebido antes de chamar o serviço.
- A execução passa a registrar `amazon:listings-import` no audit trail com
  apenas `restart`, `imported_count` e `has_more`.
- Produtos, cursores opacos e payloads de listing não são duplicados no
  evento de auditoria.
- Contexto estrangeiro é negado antes do serviço e não gera evento de
  importação.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_amazon_import_api.py`

## Verificação

- `python -m pytest -q tests/test_amazon_import_api.py tests/test_category_requirements_api.py tests/test_amazon_read.py tests/test_amazon_schema.py` — 45 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

Importação real, checkpoint PostgreSQL e credenciais SP-API continuam
dependentes de capacidade autorizada; nenhum dado foi enviado à Amazon.
