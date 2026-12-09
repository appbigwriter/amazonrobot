# Worker Platform — S21 Ads readiness clock normalization

## Escopo

Hardening do gate de prontidão de aquisição relacionado a US-34-01/US-16-02.
A avaliação permanece local, review-only e não envia campanha nem altera
orçamento externo.

## Implementado

- `assess_readiness` normaliza relógios de referência timezone-aware para UTC.
- Relógios sem timezone são tratados explicitamente como UTC.
- Tipos inválidos para `now` retornam `AdsReadinessError("now_invalid")`, em
  vez de expor `TypeError` interno.
- Timestamps de validade com offset também são normalizados antes da
  comparação.

## Arquivos

- `src/team_amazon/ads_readiness.py`
- `tests/test_ads_readiness.py`

## Verificação

- `python -m pytest -q tests/test_ads_readiness.py tests/test_ads_monitoring.py tests/test_exposure.py tests/test_exposure_api.py tests/test_ads_exposure_report.py tests/test_ads_exposure_report_api.py tests/test_ads_history_api.py tests/test_ads_unverified_envelope_api.py tests/test_budget_persistence.py` — 72 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

As dependências externas de prontidão, capacidade Amazon e autorização de
execução continuam não habilitadas. Nenhuma integração real foi executada.
