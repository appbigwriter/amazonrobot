# Worker Platform S21 — Ads reservation guard

## Entrega

- O monitoramento persistido aceita `budget_reservation_ref` vinculado ao envelope.
- A referência é validada no contexto autorizado; reserva ausente falha com `budget_reservation_not_found`.
- Aumentos positivos são bloqueados quando a reserva específica está liberada/consumida, com `reservation_unavailable`.
- Reservas `reserved` e `unknown` continuam elegíveis para revisão conforme os demais guardrails.

## Arquivos

- `src/team_amazon/api.py`
- `src/team_amazon/api_service.py`
- `tests/test_ads_monitoring_api.py`

## Verificação

- `python -m pytest -q tests/test_ads_monitoring_api.py` — executado com sucesso, incluindo reserva persistida e reconciliação.
- `python -m compileall -q src/team_amazon tests` — OK.
- `git diff --check` — OK.

## Pendências

- A reserva continua apenas uma proteção local; envio e mutação de campanha externa permanecem desabilitados.
