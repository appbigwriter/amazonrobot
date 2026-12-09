# Worker Platform — S11 — revisões imutáveis de proposta

## Entrega

- Persistência de `supersedes_id` para vincular cada revisão ao predecessor.
- `PostgresPersistence.create_proposal_revision(...)` exige `expected_revision`, valida o predecessor mais recente dentro do contexto, calcula `payload_hash`, usa idempotência e rejeita concorrência obsoleta.
- `list_proposals` expõe a relação `supersedes_id`; aprovações antigas permanecem imutáveis e não cobrem a revisão nova.
- API `POST /api/proposals/{proposal_id}/revision` com autenticação `prepare`, escopo contextual e auditoria; repetição da mesma chave retorna a primeira revisão, e revisão antiga retorna 409.

## Arquivos

- `src/team_amazon/migrations/001_custom_amazonrobot.sql` e `_reversa_sdd/sql/001_custom_amazonrobot.sql`: coluna/index aditivos.
- `src/team_amazon/persistence.py`, `src/team_amazon/api_service.py`, `src/team_amazon/api.py`.
- `tests/test_proposal_revision_persistence.py`: predecessor, hash, idempotência, stale revision e isolamento.
- `tests/test_proposal_revision_api.py`: TestClient, autenticação, repetição, 409 concorrente e 403 cross-account.

## Verificação

- `PYTHONPATH=src python -m team_amazon.persistence migrate`: aplicado apenas em `custom_amazonrobot`.
- `PYTHONPATH=src python -m pytest -q tests/test_proposal_revision_persistence.py`: **1 passed**.
- `PYTHONPATH=src python -m pytest -q tests/test_proposal_revision_api.py`: **1 passed**.
- `PYTHONPATH=src python -m compileall -q src/team_amazon`: passou.
- `git diff --check`: passou.

## Limites

- A revisão só versiona payloads já persistidos; diff visual por campo, anexos e publicação externa continuam dependentes de SPEC-30/43/47 e do executor assistido.
- Nenhuma chamada de escrita Amazon foi adicionada.
