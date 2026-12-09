# Worker Platform S24 — timezone da janela de silêncio

## Escopo

Corrigir a avaliação de `quiet_hours` para respeitar o timezone do contexto autorizado.

## Implementado

- O preview converte o relógio atual usando `context.timezone` via `zoneinfo.ZoneInfo`.
- Timezone inválido ou ausente usa UTC de forma segura; nenhuma preferência é tratada como permitida por falha de parsing.

## Verificação

- `python -m pytest -q tests/test_notification_delivery_api.py tests/test_notification_api.py tests/test_notification_policy.py` — 10 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

- Nenhuma migração ou mutação Amazon/Supabase foi necessária.
