# Worker Platform — S12 — decisões e evidências de proposta

## Entrega

- `ApprovalService`/API agora expõem decisões `rejected` e `changes_requested`, além de aprovação/revogação existentes.
- Rotas novas:
  - `POST /api/proposals/{proposal_id}/reject`
  - `POST /api/proposals/{proposal_id}/request-changes`
  - `POST /api/proposals/{proposal_id}/attachments`
  - `GET /api/proposals/{proposal_id}/attachments?revision_id=...`
- Cada decisão exige hash/revisão do payload exato, motivo, competência `approve` e chave idempotente opcional.
- Nova tabela `proposal_evidence_refs` mantém vínculo proposal↔evidence por revisão, com RLS/FORCE RLS e FKs; anexar só aceita evidências `active` do mesmo operation/account/marketplace.
- Anexo repetido é idempotente; contexto estrangeiro, revisão stale, evidência inativa ou referência inválida são recusados.

## Arquivos

- `src/team_amazon/approval_service.py` (contrato existente reutilizado), `src/team_amazon/api_service.py`, `src/team_amazon/api.py`.
- `src/team_amazon/persistence.py`: `attach_proposal_evidence` e `list_proposal_evidence`.
- `src/team_amazon/migrations/001_custom_amazonrobot.sql` e `_reversa_sdd/sql/001_custom_amazonrobot.sql`.
- `tests/test_approval_service.py`, `tests/test_proposal_revision_persistence.py`, `tests/test_proposal_decision_api.py`.

## Verificação

- `PYTHONPATH=src python -m team_amazon.persistence migrate`: aplicado somente em `custom_amazonrobot`.
- `PYTHONPATH=src python -m pytest -q tests/test_proposal_revision_persistence.py tests/test_approval_service.py`: **6 passed**.
- `PYTHONPATH=src python -m pytest -q tests/test_proposal_decision_api.py`: **1 passed**.
- `PYTHONPATH=src python -m compileall -q src/team_amazon`: passou.
- Cópias de migração permanecem idênticas; `git diff --check` deve ser executado no fechamento.

## Limites

- O anexo referencia evidência já persistida; não implementa upload físico, armazenamento de arquivos ou publicação Amazon.
- Decisões alteram apenas estado interno/auditoria; execução externa continua condicionada à aprovação aplicável, pausa/fencing e modo assistido.
