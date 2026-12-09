# Worker Platform S24 — lookup direto no preview de entrega

## Escopo

Corrigir o preview de entrega para notificações antigas, que antes eram procuradas apenas nas primeiras 100 linhas do destinatário.

## Implementado

- `WorkerPlatform.prepare_notification_delivery` reutiliza `PostgresPersistence.get_notification` com filtros explícitos de contexto e destinatário.
- Fallback para repositórios de teste sem o método novo permanece disponível.
- O preview segue assistido e sem dispatch externo; referências fora do escopo continuam 404.

## Verificação

- `python -m pytest -q tests/test_notification_delivery_api.py tests/test_notification_api.py` — 2 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

- Nenhuma migração ou mutação Amazon/Supabase foi necessária.
