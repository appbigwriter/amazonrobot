# Worker Platform — S21 / US-16-04 (avaliação do teste Ads)

## Resultado

Adicionado endpoint para avaliar um teste limitado a partir de evidências do contexto. A avaliação mantém versão e regras de decisão, recusa amostra insuficiente/desvio como inconclusiva e não permite declarar causalidade nesses casos. O resultado fica registrado como evidência operacional, sem manter/pausar/publicar campanha automaticamente.

## Arquivos

- `src/team_amazon/api_service.py`: `evaluate_limited_test`, vínculo ao teste persistido e validação de referências no contexto.
- `src/team_amazon/api.py`: `LimitedTestEvaluationPayload` e `POST /api/ads/limited-tests/{test_id}/evaluate`.
- `tests/test_ads_monitoring_api.py`: contrato HTTP de avaliação inconclusiva por amostra curta.

## Verificação

- `python -m compileall -q src/team_amazon tests/test_ads_monitoring_api.py` — passou.
- `python -m pytest -q tests/test_ads_monitoring.py tests/test_ads_monitoring_api.py tests/test_experiment_decisions.py` — **19 passed**.
- Nenhuma ação externa foi executada.

## Estado

`US-16-04` permanece `pending_review`: a avaliação vinculada e o estado inconclusivo estão cobertos; decisão humana final e reconciliação com dados reais de Ads continuam separadas.
