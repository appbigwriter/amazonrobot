# Worker Platform — S21 / US-16-03 (monitoramento Ads e stop criteria)

## Resultado

Adicionado monitoramento contextual de um teste limitado já preparado. O serviço separa gasto observado, reserva e limite, bloqueia aumento quando a exposição está stale/unknown ou no teto, e avalia critérios explícitos (`acos_gt`, `roas_lt`, `spend_gt`, `stock_below`). Métrica ausente permanece `unknown`; regra disparada bloqueia o ajuste. Tudo é persistido como evidência operacional e permanece sem mutação externa.

## Arquivos

- `src/team_amazon/ads_stop_rules.py`: avaliação determinística de critérios e dados ausentes.
- `src/team_amazon/api_service.py`: `monitor_limited_test`, vínculo ao teste persistido, monitoramento e guardrail de ajuste.
- `src/team_amazon/api.py`: `AdsMonitoringPayload` e `POST /api/ads/limited-tests/{test_id}/monitor`.
- `tests/test_ads_monitoring_api.py`: regra desconhecida sem métrica, monitor atual com autorização pendente, teto/stop rule bloqueando ajuste e isolamento HTTP.

## Verificação

- `python -m compileall -q src/team_amazon tests/test_ads_monitoring_api.py` — passou.
- `python -m pytest -q tests/test_ads_monitoring.py tests/test_ads_monitoring_api.py tests/test_exposure_api.py` — **12 passed**.
- Nenhuma chamada ou mutação Amazon/Ads foi executada.

## Estado

`US-16-03` permanece `pending_review`: observação, stop criteria e encaminhamento bloqueado estão cobertos; reservas concorrentes reais e aprovação humana permanecem no ledger de orçamento/fluxo de aprovação existente.
