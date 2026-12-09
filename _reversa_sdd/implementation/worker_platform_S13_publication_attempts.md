# Worker Platform — S13 — tentativas de publicação e reconciliação

## Entrega

- Nova tabela `publication_attempts` no schema `custom_amazonrobot`, com RLS/FORCE RLS, proposta/revisão/payload hash, status, versões, chaves de preparação/envio, referência externa e verificação.
- Persistência implementada:
  - `prepare_publication_attempt`: exige proposta aprovada, aprovação aplicável e payload exato;
  - `send_publication_attempt`: transição otimista `prepared -> sent_assisted` e idempotência;
  - `reconcile_publication_attempt`: `confirmed/partial/unknown/failed`, preservando `unknown` até decisão posterior;
  - `get/list_publication_attempts` com filtros explícitos de contexto.
- API implementada:
  - `POST /api/publications/prepare`;
  - `GET /api/publications`;
  - `POST /api/publications/{attempt_id}/send`;
  - `POST /api/publications/{attempt_id}/reconcile`.
- Rotas registram auditoria e retornam `external_mutation=false`; nenhum provedor externo é chamado.

## Verificação

- `PYTHONPATH=src python -m team_amazon.persistence migrate`: aplicado somente em `custom_amazonrobot`.
- `PYTHONPATH=src python -m pytest -q tests/test_publication_attempts.py`: **1 passed** (PostgreSQL + HTTP, 90,42s).
- `PYTHONPATH=src python -m compileall -q src/team_amazon`: passou.
- Migrações SQL mantidas idênticas entre `src/team_amazon/migrations` e `_reversa_sdd/sql`.

## Limites

- O fluxo é assistido e registra estado; não envia, cancela nem publica listing em Amazon.
- Reconciliação externa real, callback de provedor e confirmação independente continuam pendentes de capacidade/autorização.
