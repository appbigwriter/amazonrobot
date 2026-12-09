# Worker Platform — S21 — whitespace em credenciais Amazon

## Escopo

Rejeitar credenciais OAuth e IDs Amazon com espaços periféricos antes de
qualquer request.

## Implementado

- `client_id`, `client_secret` e `refresh_token` agora exigem forma sem
  whitespace periférico;
- `seller_id` e `marketplace_id` mantêm a mesma guarda;
- falha uniforme `amazon_configuration_incomplete` sem revelar valores;
- testes parametrizados cobrem os cinco campos de configuração.

## Arquivos

- `src/team_amazon/amazon_read.py`
- `tests/test_amazon_read.py`

## Verificação

- `python -m pytest tests/test_amazon_read.py -q` — 53 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_read.py` — OK.
- `git diff --check` — OK.

## Pendências

- Rotação/revogação de credenciais continua responsabilidade do provedor OAuth
  e do ambiente autorizado.
