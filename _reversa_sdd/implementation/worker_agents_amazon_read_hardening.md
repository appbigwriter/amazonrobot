# Worker agents — Amazon read connector hardening

## Stories atendidas

- `AmazonSettings.__post_init__` aplica a mesma allowlist de endpoints também
  em construção direta; tokens vazios ou não-string são rejeitados e nunca
  entram no cache.
- `get_listing` valida identidade de SKU e marketplace e valida, quando
  presentes, os shapes de `summaries`, `issues` e
  `fulfillmentAvailability`. Statuses precisam ser strings (ou listas de
  strings); quantidades precisam ser inteiros, não bools, e não negativos.
- `search_listings` valida cada item antes de retornar e rejeita SKU repetido
  na página com código estável, antes de qualquer integração/persistência do
  chamador.
- Campos ausentes continuam ausentes/desconhecidos; nenhuma ausência é
  transformada em healthy, zero ou status afirmativo.

## Arquivos e verificação

- `src/team_amazon/amazon_read.py`
- `tests/test_amazon_read.py`: endpoint direto, token vazio, identity,
  marketplace/status/issue/fulfillment/quantity shapes e SKU duplicado.
- `python -m pytest -q tests/test_amazon_read.py` — **15 passed**.
- Regressão focada dos módulos trabalhados — **68 passed**.

## Limitações

O conector permanece somente leitura e os testes usam `httpx.MockTransport`;
nenhuma chamada live ou escrita Amazon foi executada.
