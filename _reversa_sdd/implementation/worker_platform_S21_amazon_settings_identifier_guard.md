# Worker Platform — S21 — IDs de configuração Amazon

## Escopo

Validar IDs de seller e marketplace antes de montar requests Listings Items.

## Implementado

- `seller_id` e `marketplace_id` com espaços periféricos agora falham como
  `amazon_configuration_incomplete`;
- valores válidos continuam inalterados e não são normalizados silenciosamente;
- teste parametrizado cobre ambos os identificadores antes da rede.

## Arquivos

- `src/team_amazon/amazon_read.py`
- `tests/test_amazon_read.py`

## Verificação

- `python -m pytest tests/test_amazon_read.py -q` — 49 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_read.py` — OK.
- `git diff --check` — OK.

## Pendências

- Validação de requisitos de credencial continua limitada a presença/formato;
  valores nunca são registrados em logs ou respostas.
