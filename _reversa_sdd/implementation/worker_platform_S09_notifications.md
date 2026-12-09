# Worker Platform — S09 — notificações internas e preferências

## Stories cobertas

- SPEC-24 / US-24-01: central interna persistida, filtrada por contexto e destinatário.
- SPEC-24 / US-24-02: leitura idempotente, versão otimista e chave de evento/idempotência para não duplicar o mesmo evento.
- SPEC-24 / US-24-03: preferências por destinatário, frequência, janela de silêncio e canais requeridos; canais externos permanecem inativos e retornam `pending_reasons` sem qualquer tentativa de envio.
- Parte local de US-24-04: estado de entrega continua distinguível no registro (`pending`, `delivered`, `failed`, `suppressed`, `expired`, `unknown`); não há executor externo.

## Arquivos

- `src/team_amazon/migrations/001_custom_amazonrobot.sql` e `_reversa_sdd/sql/001_custom_amazonrobot.sql`: tabelas `notifications` e `notification_preferences`, índices e RLS/FORCE RLS no schema `custom_amazonrobot`; cópias byte-idênticas.
- `src/team_amazon/persistence.py`: CRUD contextual, idempotência por evento/chave, paginação, marcação de leitura com `expected_version`, preferências efetivas/requeridas e conflitos otimistas.
- `src/team_amazon/api_service.py`: métodos da camada HTTP sobre o repositório PostgreSQL.
- `src/team_amazon/api.py`: `GET/POST /api/notifications`, `POST /api/notifications/{id}/read`, `GET/PUT /api/notifications/preferences`; a criação HTTP só permite o ator autenticado como destinatário.
- `tests/test_notification_persistence.py`: roundtrip PostgreSQL, isolamento entre contas, idempotência, leitura e preferências.
- `tests/test_notification_api.py`: contrato TestClient, autenticação, destinatário divergente (403), filtros, leitura e preferências.
- `tests/test_notification_contracts.py`: validações offline de payload e canais externos pendentes.

## Verificação

- `python -m team_amazon.persistence migrate` (com `PYTHONPATH=src`): aplicado `001_custom_amazonrobot.sql` no schema autorizado `custom_amazonrobot`; nenhum outro schema foi tocado.
- `PYTHONPATH=src python -m pytest -q tests/test_notifications.py tests/test_notification_contracts.py`: **11 passed**.
- `PYTHONPATH=src python -m pytest -q tests/test_notification_api.py tests/test_notification_persistence.py`: **2 passed** em PostgreSQL real, 1m57s.
- `PYTHONPATH=src python -m compileall -q src/team_amazon`: passou.
- `git diff --check`: passou (avisos de normalização CRLF do Git somente).
- Hash dos dois arquivos SQL: idêntico (`2d1f781f72367d6a225d71b1cd254fba9ada340932338a5c53483a2b343a9ce0`).

## Pendências e limites

- Não existe envio de email/SMS/webhook nem teste contra Amazon/provedor: canais externos ficam explicitamente pendentes, conforme modo assistido e autorização disponível.
- O destinatário da rota HTTP é sempre o usuário autenticado; distribuição para gestores deverá ser feita por um worker autorizado, após revalidar acesso ao objeto de origem.
- A auditoria SPEC-01..10/44..48 não foi alterada porque US-24 não pertence ao ledger de escopo deste worker; este relatório é a evidência da fatia adicional.
