# Worker Platform S22 — CAS de preferências de notificações

## Escopo

Cobertura de contrato para a versão otimista de preferências de notificação (US-24-03), incluindo a política fail-closed para canais externos.

## Verificação

- `python -m pytest -q tests/test_notification_api.py tests/test_notification_delivery_api.py` — 2 passed.
- Roundtrip PostgreSQL confirma preferência de email solicitada como pendente/inativa.
- Nova asserção confirma atualização com `expected_version` obsoleta retorna HTTP 409.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

- Nenhuma alteração de schema ou mutação externa foi necessária.
- Canais externos continuam sem envio de teste implícito e exigem configuração/autorização posterior.
