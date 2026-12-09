# Worker Platform — incremento aprovação/revisão

Data: 2026-12-09

## Escopo

Incremento backend para as histórias US-07-02 (vincular aprovação à revisão), US-07-04 (revogar regra e revalidar despacho) e apoio parcial a US-20-03/US-20-04. A mudança permanece restrita ao schema `custom_amazonrobot`; não há escrita em outros schemas, Amazon ou API HTTP.

## Entregas

- Adicionado `src/team_amazon/approval_service.py` como seam server-side para a API: exige autorização `approve` do ator, valida revisão/hash antes do comando, delega a decisão contextual ao repositório e expõe pré-condição de despacho que rejeita aprovação revogada.
- Expostos no adaptador HTTP os endpoints de aprovação já existentes (aprovar/listar/revogar) através do serviço/repositório, além de `POST /api/proposals/{proposal_id}/dispatch-check`, que não chama Amazon e somente admite o payload/revisão atualmente aprovados.
- Exposto `GET /api/audit` com filtros de resultado/objeto/correlação e paginação por cursor opaco amarrado ao contexto e ao conjunto de filtros; cursor incompatível retorna erro seguro para recarga.
- Exposto `GET /api/audit/{event_id}`: revalida o contexto, redige metadados com aparência de segredo e só retorna `basis_refs`/`evidence_refs` ativos; referência ausente é negada sem conteúdo.
- Exposto `GET /api/reports/history` com resumo dos relatórios persistidos (período, checksum, contagem, cobertura e avisos), sem retornar o CSV bruto.
- Adicionada a tabela `executions` e CRUD contextual para preparação, envio assistido e reconciliação (`prepared`, `sent_assisted`, `unknown`, `partial`, `confirmed`, `failed`), com versionamento, idempotência e referência externa.
- Expostos `POST /api/executions/prepare`, `GET /api/executions`, `POST /api/executions/{id}/send` e `POST /api/executions/{id}/reconcile`; nenhum endpoint chama Amazon.
- Adicionada a barreira persistida `pause_barriers` com estado `running/requested/paused`, versão otimista e geração de fencing; `prepare_execution`/`send_execution` travam a mesma linha antes de aceitar trabalho.
- Expostos `GET /api/pause`, `POST /api/pause/request`, `POST /api/pause/confirm` e `POST /api/pause/resume`; solicitações repetidas são idempotentes e retomadas incrementam a geração.
- Execuções preparadas agora persistem `pause_generation`; após uma pausa e retomada, o envio de uma execução antiga retorna `fencing_stale` e exige novo prepare/revalidação.
- Adicionada a tabela `export_jobs` e os endpoints `POST /api/exports/executions` e `GET /api/exports/{id}`. O snapshot é saneado, tem checksum, TTL limitado e chave idempotente; a validade é comparada pelo relógio PostgreSQL.
- O download de exportação envia `Cache-Control: no-store` e `Content-Disposition` JSON; `GET /api/exports/{id}/metadata` expõe somente esquema, checksum, contagem, cobertura e validade, sem o payload.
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
- `tests/test_approval_service.py`
- `tests/test_vertical_acceptance.py`
- `tests/test_persistence.py` (histórico paginado e isolamento)
- `tests/test_vertical_acceptance.py` (detalhe protegido e histórico de relatórios)
- `tests/test_vertical_acceptance.py` (execução assistida e reconciliação)
- `_reversa_sdd/implementation/worker_story_audit_platform.json`

## Verificação

Comandos executados:

```text
python -m compileall -q src/team_amazon
python -m pytest -q tests/test_platform_runtime.py tests/test_task_service.py tests/test_sync_service.py tests/test_report_import.py
python -m team_amazon.persistence migrate
python -m pytest -q tests/test_persistence.py -k contextual_roundtrip
python -m pytest -q tests/test_persistence.py
python -m pytest -q tests/test_approval_service.py tests/test_persistence.py
```

Resultados:

- `37 passed in 0.12s` nos testes rápidos.
- Migração explícita aplicada somente em `custom_amazonrobot`: `{"status":"migrated","versions":["001_custom_amazonrobot.sql"]}`.
- Roundtrip focalizado: `1 passed, 2 deselected in 7.03s`.
- Persistência completa: `3 passed in 6.23s`.
- Serviço server-side + persistência: `6 passed in 6.39s`.
- Contrato API + aprovação vertical: `9 passed in 8.77s`.
- Persistência + API + histórico: `9 passed in 24.81s`.
- Detalhe protegido + histórico de relatórios: `4 passed in 17.04s`.
- Execução PostgreSQL + vertical: `4 passed in 17.82s`.
- Barreira de pausa PostgreSQL + vertical: `4 passed in 21.85s`.
- Fencing de geração PostgreSQL + vertical: `4 passed in 21.21s`.
- Exportação com idempotência/expiração PostgreSQL + vertical: `4 passed in 22.26s`.
- Metadados/cabeçalhos de download + vertical: `4 passed in 25.58s`.
- Suíte completa após reaplicação da migração: `146 passed in 15.67s` (342 warnings de depreciação do FastAPI).
- A relação decisão→proposta usa `ON DELETE CASCADE` apenas para teardown/remoção explícita; updates e revogações preservam a trilha imutável.
- Nenhum segredo foi impresso ou registrado.

## Pendências

- Competência/política do aprovador e orçamento externo continuam fora deste incremento.
- Worker de despacho ainda precisa revalidar decisão revogada antes de qualquer chamada externa.
- Reconciliação de timeout/aplicação parcial e execução em voo continuam assistidas; a tabela de decisões não afirma cancelamento externo.
- A integração HTTP deve consumir `record_approval`, `revoke_approval` e `list_approvals`; não editei `api_service.py` neste incremento.
- A integração HTTP deve consumir `ApprovalService.decide`, `revoke` e `applicable_for_dispatch`, evitando repetir somente a comparação de hash no adaptador.
- O teste vertical confirma aprovação, consulta da trilha, dispatch-check permitido, revogação e dispatch-check bloqueado; ainda não há chamada externa real nem reconciliação de timeout.
- O histórico HTTP confirma página seguinte sem repetição e rejeição de cursor com filtro divergente; detalhes de referências protegidas e exportação permanecem pendentes.
- O vertical também confirma detalhe permitido, referência inexistente negada e resumo de relatório sem CSV bruto; exportação assíncrona/arquivo expirável continua pendente.
- O vertical confirma preparação vinculada à aprovação, envio idempotente, timeout desconhecido, confirmação posterior, referência externa e histórico; despacho Amazon real e pausa/fencing continuam pendentes.
- O vertical confirma solicitação repetida sem nova versão, confirmação, bloqueio de prepare/send durante pausa e retomada com nova geração; fencing distribuído entre múltiplos processos e cancelamento externo continuam fora do modo assistido.
- O vertical confirma que uma execução preparada antes da pausa não é autorizada automaticamente após retomada; o lock de linha PostgreSQL serializa os adaptadores, mas teste de carga multi-processo e cancelamento externo continuam pendentes.
- O vertical confirma export repetido sem duplicação, leitura autorizada e negação de conta estrangeira; expiração foi exercitada diretamente no banco e exportação assíncrona/arquivo físico continuam pendentes.
- O vertical também confirma `no-store`, `attachment` e metadados sem payload; não há arquivo persistente local nem job assíncrono, mantendo o modo seguro até infraestrutura de armazenamento ser autorizada.

## Auto-revisão

O vínculo é protegido por predicados explícitos de operação/conta/marketplace em todas as consultas e por RLS. A decisão não é sobrescrita: aprovação e revogação geram linhas separadas. Payload alterado, revisão antiga, contexto diferente e chave idempotente conflitante são tratados como conflito seguro. A migração é repetível via checksum do CLI; não há alteração implícita no startup da API.
