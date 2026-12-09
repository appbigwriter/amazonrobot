# Worker Platform S24 — política de notificação inválida

## Escopo

Fechar o contrato fail-closed para preferências de silêncio malformadas no preview de entrega.

## Verificação

- `python -m pytest -q tests/test_notification_delivery_api.py tests/test_notification_api.py tests/test_notification_policy.py` — 10 passed.
- Caso inválido (`quiet_hours.from` fora de `HH:MM`) retorna HTTP 400 com `notification_policy_invalid` e não produz conteúdo.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

- Nenhuma migração ou mutação externa foi necessária.
