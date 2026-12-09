# Worker Platform S24 — política de supressão no preview de notificações

## Escopo

Aplicar preferências persistidas ao preview interno de entrega, sem enviar mensagens externas.

## Implementado

- `prepare_notification_delivery` agora avalia `frequency=off` e janelas `quiet_hours`/`quiet_window` através da política local.
- Estados suprimidos retornam `content=None`, motivo explícito e `external_mutation=not_executed`.
- Falhas de formato da política são fail-closed como `notification_policy_invalid`.
- Preferências `digest` e canais externos não configurados preservam o comportamento contratado existente.

## Verificação

- `python -m pytest -q tests/test_notification_delivery_api.py tests/test_notification_api.py tests/test_notification_policy.py` — 10 passed.
- Cobertura inclui preferência desligada, canal externo pendente, timeout desconhecido, CAS de preferência e isolamento.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

- Nenhuma migração ou mutação Amazon/Supabase foi necessária.
- Digest permanece preparado localmente; nenhum dispatch externo é realizado.
