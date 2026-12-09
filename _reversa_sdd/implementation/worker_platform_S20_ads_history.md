# Worker Platform — S20 Ads limited-test history

## Entrega

Adicionei `GET /api/ads/limited-tests/{test_id}/history`, consulta contextual da timeline de prepare/monitor/evaluate. A resposta resume apenas evidence id, fase, timestamp, status e versão; budget, targeting, métricas e payloads de decisão não são expostos. A consulta também registra `ads:limited-test-history`.

## Arquivos

- `src/team_amazon/api_service.py`
- `src/team_amazon/api.py`
- `tests/test_ads_history_api.py`

## Verificação

```text
python -m pytest -q tests/test_ads_history_api.py tests/test_ads_audit_api.py tests/test_ads_monitoring.py tests/test_limited_test.py
19 passed, 294 warnings in 1.49s
python -m compileall -q src/team_amazon tests
git diff --check
```

Nenhuma campanha, orçamento ou integração Amazon foi alterada.
