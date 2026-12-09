# Worker Platform S21 — Ads monitor audit provenance

## Entrega

- A auditoria de `ads:limited-test-monitor` registra `budget_source` e `budget_envelope_ref` quando disponíveis.
- Nenhum limite, reserva, gasto ou métrica é incluído no evento de auditoria.
- O comportamento continua compatível com monitoramento que usa somente entrada operacional.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_ads_audit_api.py`

## Verificação

- `python -m pytest -q tests/test_ads_audit_api.py` — executado com sucesso.
- `python -m compileall -q src/team_amazon tests` — OK.
- `git diff --check` — OK.

## Pendências

- Auditoria não substitui reconciliação de campanha externa; apenas registra proveniência contextual do cálculo.
