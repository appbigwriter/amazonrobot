# Worker Platform — S21 Ads delivery metric types

## Escopo

Hardening do contrato de avaliação de entrega ligado a US-16-04/US-34-04.
O cálculo continua observacional e não afirma causalidade nem executa ajustes
em campanhas.

## Implementado

- `evaluate_delivery` valida `minimum_clicks` como inteiro não negativo e não
  aceita booleanos ou strings.
- `clicks` e `impressions` são tratados como contagens inteiras; valores
  fracionários, negativos, não finitos ou booleanos falham com
  `delivery_metric_invalid`.
- A regra de amostra mínima permanece explícita em `missing_data` e mantém
  decisões imaturas como `inconclusive`.

## Arquivos

- `src/team_amazon/ads_readiness.py`
- `tests/test_ads_readiness.py`

## Verificação

- `python -m pytest -q tests/test_ads_readiness.py` — 20 passed.
- Suite Ads/exposição/orçamento — 77 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

Dados de Ads reais, atribuição externa e execução de campanha continuam fora
do escopo autorizado. Nenhuma mutação Amazon foi executada.
