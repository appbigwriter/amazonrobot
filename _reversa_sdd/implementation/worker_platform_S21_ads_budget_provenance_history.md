# Worker Platform S21 — Ads budget provenance history

## Entrega

- O histórico de teste limitado mostra somente a origem do orçamento, referência do envelope e verificação do teto nativo.
- Valores de limite, reserva, gasto e métricas continuam fora da resposta histórica.
- O teste PostgreSQL de monitoramento agora remove também envelope e reservas temporários, evitando fixture residual.

## Arquivos

- `src/team_amazon/api_service.py`
- `tests/test_ads_history_api.py`
- `tests/test_ads_monitoring_api.py`

## Verificação

- `python -m pytest -q tests/test_ads_history_api.py tests/test_ads_monitoring_api.py` — executado com sucesso.
- `python -m compileall -q src/team_amazon tests` — OK.
- `git diff --check` — OK.

## Pendências

- O histórico não substitui reconciliação de campanha externa; origem e teto permanecem declarados pelo envelope autorizado.
