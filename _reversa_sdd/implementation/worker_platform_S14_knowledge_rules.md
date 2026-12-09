# Worker Platform S14 — regras de conhecimento contextualizadas

## Escopo

Implementei a fatia persistente/API da SPEC-37 (US-37-01 a US-37-04) sem
transformar conteúdo de regra em permissão ou execução externa.

## Entrega

- Adicionada a tabela `custom_amazonrobot.knowledge_rules`, com escopo
  operation/account/marketplace, revisão imutável, fonte/natureza/data,
  aplicabilidade (`scope`), suporte, decisões afetadas, `supersedes_id`,
  idempotência, RLS/FORCE RLS e índices.
- A migration empacotada e o espelho `_reversa_sdd/sql` permanecem byte a byte
  idênticos; aplicação continua explícita pelo CLI `python -m
  team_amazon.persistence migrate`.
- `PostgresPersistence` agora fornece `create_knowledge_rule`,
  `get_knowledge_rule`, `list_knowledge_rules`,
  `create_knowledge_rule_revision` e `retire_knowledge_rule`. A validação
  reutiliza `rules.register_rule`; revisão stale gera conflito, a versão antiga
  fica preservada como `stale`, e respostas sempre incluem
  `execution_effect=False`/`authorization_unchanged=True`.
- `WorkerPlatform` expõe os métodos e a API oferece `GET/POST /api/rules`,
  `POST /api/rules/{id}/revision` e `POST /api/rules/{id}/retire`, todos
  contextualizados e autenticados, com auditoria e `external_mutation=False`.

## Testes e verificação

- `python -m pytest -q tests/test_rules_contract.py` — **8 passed**.
- `python -m pytest -vv tests/test_knowledge_rules_persistence.py::test_knowledge_rules_are_contextual_versioned_and_idempotent` — **1 passed** (70,20 s; PostgreSQL real, schema `custom_amazonrobot`).
- `python -m pytest -q tests/test_knowledge_rules_api.py` — **1 passed** (29,30 s; TestClient/auth/escopo/revisão/invalidação).
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou; apenas avisos de normalização LF/CRLF já presentes.
- Migração aplicada via `python -m team_amazon.persistence migrate` sem
  imprimir DSN/segredos; cópia SQL verificada como idêntica.

## Pendências/limites

- A geração automática de tarefas de reavaliação de decisões afetadas ainda
  depende da integração de tarefas da SPEC-06; a persistência retorna
  `affected_decisions` e `reassessment_required` para esse handoff.
- Busca de regras continua deliberadamente contextual e explícita; nenhum
  conteúdo externo é lido, publicado ou executado por esta fatia.
