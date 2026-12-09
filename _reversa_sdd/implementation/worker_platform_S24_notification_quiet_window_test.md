# Worker Platform S24 — cobertura de janela de silêncio

## Escopo

Completar a validação da política de preferências no preview de entrega, demonstrando supressão de uma janela persistida `quiet_hours`.

## Verificação

- `python -m pytest -q tests/test_notification_delivery_api.py tests/test_notification_api.py tests/test_notification_policy.py` — 10 passed.
- O contrato cobre `frequency=off`, janela silenciosa dinâmica, canal externo não configurado, timeout desconhecido e CAS de preferência.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

- Nenhuma alteração de schema ou mutação externa foi necessária.
- Digest continua sem dispatch real; segue preparação assistida.
