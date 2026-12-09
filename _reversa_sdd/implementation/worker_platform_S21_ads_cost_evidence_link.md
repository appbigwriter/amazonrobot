# Worker Platform S21 — Ads evaluation cost evidence

## Entrega

- A avaliação de teste limitado aceita `cost_evidence_refs` explícitos e limitados.
- Referências de custo são deduplicadas, validadas no contexto atual e incluídas na avaliação sem expor payload financeiro bruto.
- O resultado retorna `cost_evidence_refs` e `costs_linked`, deixando claro quando não houve vínculo; nenhum custo é inferido como zero.
- Replay idempotente da avaliação continua preservado.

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

- A origem dos custos continua sendo uma evidência fornecida pelo operador; não há leitura ou escrita de campanha Amazon real.
