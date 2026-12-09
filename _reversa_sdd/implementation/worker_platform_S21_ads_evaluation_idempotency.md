# Worker Platform S21 — Ads evaluation idempotency

## Entrega

- `LimitedTestEvaluationPayload` aceita uma chave idempotente limitada a 200 caracteres.
- A rota `POST /api/ads/limited-tests/{test_id}/evaluate` propaga a chave ao serviço.
- `WorkerPlatform.evaluate_limited_test` grava `operator:ads-evaluation` com a chave; reenvios retornam a evidência original sem duplicar decisão.
- O fluxo permanece somente de avaliação/registro: não inicia campanha nem altera a Amazon.

## Arquivos

- `src/team_amazon/api.py`
- `src/team_amazon/api_service.py`
- `tests/test_ads_audit_api.py`
- `tests/test_ads_monitoring_api.py`

## Verificação

- `python -m pytest -q tests/test_ads_audit_api.py tests/test_ads_monitoring_api.py` — executado com sucesso, incluindo roundtrip PostgreSQL.
- `python -m compileall -q src/team_amazon tests` — OK.
- `git diff --check` — OK.

## Pendências

- Avaliação causal/experimento externo e qualquer publicação Ads continuam fora do escopo; resultados insuficientes permanecem inconclusivos.
