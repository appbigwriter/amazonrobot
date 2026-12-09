# Worker Platform — S21 Amazon read contract hardening

## Escopo

Hardening do conector Listings Items read-only, relacionado às stories de
conexão/contexto e retomada de sincronização. Os testes usam `httpx.MockTransport`;
nenhuma chamada real à Amazon foi realizada.

## Implementado

- `AmazonSettings` rejeita credenciais/identificadores ausentes, não-string ou
  apenas whitespace antes de criar o cliente.
- `get_listing` rejeita SKU inválido antes de solicitar token ou fazer rede.
- `search_listings` valida cursor de página opcional e rejeita cursores vazios,
  não-string ou acima de 2.000 caracteres.
- Respostas de busca validam paginação e `nextToken` sem retornar cursores
  malformados ao chamador.
- A resposta é limitada a 20 itens, alinhada ao `pageSize` enviado, evitando
  aceitar uma página inesperadamente grande.

## Arquivos

- `src/team_amazon/amazon_read.py`
- `tests/test_amazon_read.py`

## Verificação

- `python -m pytest -q tests/test_amazon_read.py` — 29 passed.
- `python -m pytest -q tests/test_amazon_read.py tests/test_amazon_schema.py tests/test_onboarding_flow.py tests/test_listing_ai.py tests/test_listing_actions.py tests/test_listing_variations.py tests/test_listing_quality.py tests/test_listing_diff.py` — 85 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

Autorização, disponibilidade e comportamento efetivo do SP-API permanecem
dependentes de capacidade externa. O cliente continua sem operações de escrita.
