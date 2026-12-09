# Worker Platform S21 — Ads evaluation history provenance

## Entrega

- O histórico de teste limitado expõe apenas `baseline_linked`, `costs_linked` e `cost_evidence_count` para a fase de avaliação.
- IDs de evidência, payloads financeiros e métricas continuam fora do histórico redigido.
- A proveniência complementa as flags `budget_source` e `native_limit_verified` já expostas para monitoramento.

## Arquivos

- `src/team_amazon/api_service.py`
- `tests/test_ads_history_api.py`

## Verificação

- `python -m pytest -q tests/test_ads_history_api.py` — executado com sucesso.
- `python -m compileall -q src/team_amazon tests` — OK.
- `git diff --check` — OK.

## Pendências

- A qualidade das evidências e atribuição causal exige revisão humana; o histórico não cria conclusão automática.
