# Worker Platform S21 — Ads monitor persisted budget

## Entrega

- O monitor de teste limitado aceita opcionalmente `budget_envelope_ref`, `budget_period_start` e `budget_period_end`.
- Quando informados, limite, reserva, leitura de gasto, tolerância e revisão de política vêm do envelope contextualizado no PostgreSQL; números conflitantes do cliente são ignorados.
- Envelope com `native_limit_verified=false` bloqueia aumento positivo com `native_limit_unverified`.
- O caminho sem envelope permanece explícito como `budget_source=operator_input`, preservando compatibilidade para fixtures e modo assistido.
- Nenhuma campanha Amazon é alterada.

## Arquivos

- `src/team_amazon/api.py`
- `src/team_amazon/api_service.py`
- `tests/test_ads_monitoring_api.py`

## Verificação

- `python -m pytest -q tests/test_ads_monitoring_api.py tests/test_ads_audit_api.py` — executado com sucesso, incluindo roundtrip PostgreSQL com envelope persistido.
- `python -m compileall -q src/team_amazon tests` — OK.
- `git diff --check` — OK.

## Pendências

- O envelope precisa ser alimentado por uma leitura autorizada; não há adapter de campanha real nem garantia de teto externo.
