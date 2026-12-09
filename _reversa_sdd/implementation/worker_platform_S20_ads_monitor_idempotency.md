# Worker Platform S20 — Ads monitor idempotency

## Entrega

- O contrato `AdsMonitoringPayload` aceita `idempotency_key` limitado a 200 caracteres.
- A rota `POST /api/ads/limited-tests/{test_id}/monitor` propaga a chave ao serviço.
- `WorkerPlatform.monitor_limited_test` persiste a evidência `operator:ads-monitoring` com a chave; replay devolve a evidência original sem nova mutação.
- Corrigido o mesmo gap no preparo: `prepare_limited_test` já recebia a chave, mas não a repassava a `_record`; agora a preparação também é deduplicada.
- Mantido o modo assistido/fail-closed: nenhuma escrita externa na Amazon.

## Arquivos

- `src/team_amazon/api.py`
- `src/team_amazon/api_service.py`
- `tests/test_ads_audit_api.py`
- `tests/test_ads_monitor_idempotency.py`
- `tests/test_ads_monitoring_api.py`
- `tests/test_limited_test_api.py`

## Verificação

- `python -m pytest -q tests/test_ads_audit_api.py tests/test_ads_monitor_idempotency.py tests/test_limited_test_api.py tests/test_ads_monitoring_api.py` — **6 passed** (inclui roundtrips PostgreSQL disponíveis).
- `python -m pytest -q` sobre a suíte Ads/exposure/limited — **59 passed** na execução anterior desta fatia.
- `python -m compileall -q src/team_amazon tests` — OK.
- `git diff --check` — OK.

## Pendências

- O replay é idempotência de evidência contextual; publicação/alteração externa continua deliberadamente desabilitada até autorização e adapter comprovado.
- A suíte continua emitindo apenas warnings de depreciação do FastAPI/asyncio, sem falhas.
