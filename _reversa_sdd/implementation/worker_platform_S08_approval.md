# Worker Platform — incremento aprovação/revisão

Data: 2026-12-09

## Escopo

Incremento backend para as histórias US-07-02 (vincular aprovação à revisão), US-07-04 (revogar regra e revalidar despacho) e apoio parcial a US-20-03/US-20-04. A mudança permanece restrita ao schema `custom_amazonrobot`; não há escrita em outros schemas, Amazon ou API HTTP.

## Entregas

- Adicionada a tabela `custom_amazonrobot.approval_decisions`, com RLS FORCE, política de contexto explícita e nenhum grant para `anon`/`PUBLIC`.
- Decisões persistem revisão, payload JSON exato, hash canônico SHA-256, ator, motivo, chave de comando e timestamp.
- `PostgresPersistence.record_approval(...)` valida contexto, revisão e payload antes de gravar; comandos repetidos com a mesma chave são idempotentes e uma chave reutilizada para outro conteúdo é rejeitada.
- `PostgresPersistence.revoke_approval(...)` registra revogação imutável somente para aprovação vigente e altera a proposta para `revoked`; a trilha anterior permanece consultável por `list_approvals(...)`.
- A migração empacotada e a cópia documental `_reversa_sdd/sql/001_custom_amazonrobot.sql` permanecem byte-a-byte iguais.
- `worker_story_audit_platform.json` foi atualizado: US-07-02 passou de `pending_review` a `partial`, e US-07-04 recebeu evidência de roundtrip. Nenhuma história foi marcada como aceita.

## Arquivos

- `src/team_amazon/persistence.py`
- `src/team_amazon/migrations/001_custom_amazonrobot.sql`
- `_reversa_sdd/sql/001_custom_amazonrobot.sql`
- `tests/test_persistence.py`
- `_reversa_sdd/implementation/worker_story_audit_platform.json`

## Verificação

Comandos executados:

```text
python -m compileall -q src/team_amazon
python -m pytest -q tests/test_platform_runtime.py tests/test_task_service.py tests/test_sync_service.py tests/test_report_import.py
python -m team_amazon.persistence migrate
python -m pytest -q tests/test_persistence.py -k contextual_roundtrip
python -m pytest -q tests/test_persistence.py
```

Resultados:

- `37 passed in 0.12s` nos testes rápidos.
- Migração explícita aplicada somente em `custom_amazonrobot`: `{"status":"migrated","versions":["001_custom_amazonrobot.sql"]}`.
- Roundtrip focalizado: `1 passed, 2 deselected in 7.03s`.
- Persistência completa: `3 passed in 6.23s`.
- Nenhum segredo foi impresso ou registrado.

## Pendências

- Competência/política do aprovador e orçamento externo continuam fora deste incremento.
- Worker de despacho ainda precisa revalidar decisão revogada antes de qualquer chamada externa.
- Reconciliação de timeout/aplicação parcial e execução em voo continuam assistidas; a tabela de decisões não afirma cancelamento externo.
- A integração HTTP deve consumir `record_approval`, `revoke_approval` e `list_approvals`; não editei `api_service.py` neste incremento.

## Auto-revisão

O vínculo é protegido por predicados explícitos de operação/conta/marketplace em todas as consultas e por RLS. A decisão não é sobrescrita: aprovação e revogação geram linhas separadas. Payload alterado, revisão antiga, contexto diferente e chave idempotente conflitante são tratados como conflito seguro. A migração é repetível via checksum do CLI; não há alteração implícita no startup da API.
