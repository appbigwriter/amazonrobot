# Worker Platform — S21 Ads monitoring clock normalization

## Escopo

Hardening local do monitoramento contínuo de Ads ligado a US-46-04. O
monitor continua somente leitura: não pausa campanha, não altera orçamento e
não chama Amazon.

## Implementado

- `monitor_ads_budget` normaliza timestamps de observação com offset para UTC
  antes da comparação.
- Relógios de referência `datetime` sem timezone são tratados como UTC, para
  evitar comparação ambígua entre horários.
- Valores `now` que não sejam `datetime` falham com
  `AdsMonitoringError("now_invalid")`.
- A regra existente de rejeitar leituras futuras permanece fail-closed.

## Arquivos

- `src/team_amazon/ads_monitoring.py`
- `tests/test_ads_monitoring.py`

## Verificação

- `python -m pytest -q tests/test_ads_monitoring.py tests/test_exposure.py tests/test_ads_readiness.py tests/test_exposure_api.py tests/test_ads_exposure_report.py tests/test_ads_exposure_report_api.py tests/test_ads_history_api.py tests/test_ads_unverified_envelope_api.py tests/test_budget_persistence.py` — 70 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

US-46-04 permanece parcial quanto a fonte real de Ads, teto nativo e
reconciliação externa. O incremento valida apenas o contrato local e a
semântica de tempo necessária para a leitura segura.
