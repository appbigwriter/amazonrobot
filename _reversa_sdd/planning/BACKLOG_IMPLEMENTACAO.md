# Team Amazon — Report de Lacunas e Backlog Priorizado de Implementação

**Data:** 10 de dezembro de 2026  
**Base auditada:** [story_status.json](../implementation/story_status.json), [FASE_0_PILOTO.md](FASE_0_PILOTO.md), `src/team_amazon/api.py`, `app/ui/api.ts` e `app/web/src/`.

### Atualização de execução — 10/12/2026
- **Listings Write controlado:** `GET /api/integrations/capabilities` agora detalha os bloqueadores de política, credenciais, contexto e assinatura SigV4; a UI de execução permite solicitar envio externo somente com `execute_external`, perfil `admin` e `authorized_reference`. O resultado permanece `awaiting_confirmation` até leitura externa e reconciliação. Evidência: commits `f11eb62`, `4588cb3`, `tests/test_listings_write_connector.py`, `tests/test_runtime_governance_api.py`, `tests/ui/api.test.ts`.
- **Amazon Ads:** sincronização de campanhas é opt-in e somente leitura; orçamento possui rota de mutação controlada, guardrails, idempotência, aprovação e reconciliação. Evidência: commits `14848d7`, `a606d2c`, `tests/test_listings_write_connector.py`, `tests/test_runtime_governance_api.py`.
- **Notificações externas:** e-mail/webhook agora exigem `execute_external=true` e `authorization_ref`; sem isso o servidor retorna `eligible_for_review` e não chama o provider. Quiet hours continuam suprimindo sem mutação. Evidência: commit `1241d9f`, `tests/test_conceptual_alignment_api.py`.
- **Easypanel:** criado [EASYPANEL_DEPLOY.md](../../docs/EASYPANEL_DEPLOY.md) com a separação API/worker, ambiente compartilhado e diagnóstico para não configurar o Supabase errado. Evidência: commit `169babf`.
- **Compose Easypanel:** adicionado [`compose.easypanel.yml`](../../compose.easypanel.yml), sem dependência de `.env` no checkout; o painel injeta o ambiente nos serviços. Evidência: commit `96decb4`; `docker compose ... config --quiet` validado.
- **Preflight seguro:** `python -m team_amazon.preflight` verifica ambiente de leitura, autoridade e chaves SigV4 sem imprimir valores. Evidência: `tests/test_preflight.py` (2 passed) e commit desta atualização.
- **Ledger de publicação corrigido:** `US-15-03` e `US-15-04` agora refletem `partial`, com evidências do fluxo de publicação/reconciliação e pendências reais de credenciais/readback; `scripts/story_status.py` regenerou `STORY_STATUS.md` e as contagens (`171 partial`, `21 pending_review`).
- **Verificação integrada pós-alterações:** `python -m pytest -q -m "not integration"` — **775 passed, 37 deselected**; `npm test -- --run` — **78 passed**; `npm run build` — concluído.
- **Preflight server-authoritative:** adicionada a rota autenticada `GET /api/ops/preflight` e o método `ApiClient.opsPreflight`, usando ambiente resolvido pelo Vault e retornando somente nomes/estados redigidos. Evidência: `tests/test_runtime_governance_api.py`, `tests/test_preflight.py`, `tests/ui/api.test.ts`.
- **Preflight no dashboard:** `OperationsPosturePanel` consulta o preflight e mostra status, variáveis ausentes e próximas ações sem exibir valores secretos. UI/build verificados.
- **Worker resiliente:** cobertura adicionada para o caminho de claim atômico até esvaziar a fila; o worker continua isolado da thread HTTP e preserva a retomada de jobs stale documentada no runbook. Evidência: `tests/test_worker_contexts.py` (7 passed).
- **Reconciliação Ads/exposição:** `US-16-02..04` e `US-46-03..04` foram atualizadas de `pending`/`pending_review` para `partial`, com evidências dos fluxos de teste limitado, monitoramento idempotente, avaliação inconclusiva, validação econômica e relatório de exposição. Evidência: `GrowthCampaignsPanel.tsx`, `api_service.py`, `ads_readiness.py`, `ads_exposure_report.py` e 41 testes Ads aprovados; permanecem pendentes credenciais, ingestão contínua e reconciliação reais da Amazon.
- **Reconciliação de Dossiê, Custom, Oferta e Autonomia:** `US-14-04`, `US-17-02..04`, `US-18-01..04` e `US-22-03` foram atualizadas para `partial`, com evidências de navegação do dossiê, proposta/ativação Custom, readiness econômico, cenários de preço/logística, mudança comercial controlada e regras de autonomia persistentes. Evidência: painéis correspondentes, rotas server-authoritative e 52 testes direcionados aprovados; permanecem pendentes validações externas, credenciais, readback e auditoria manual.
- **Reconciliação de onboarding:** `US-11-01..04` foram atualizadas para `partial`, com evidências de sessão persistida, controle de revisão, mapeamento de produtos/fontes, perguntas adaptativas, resolução de contradições e preparação de diagnóstico. Evidência: `OnboardingPanel.tsx`, `onboarding_flow.py`, `interview_ai.py` e 29 testes direcionados aprovados; permanecem pendentes validação no ambiente implantado e provedor LLM real.
- **Compatibilidade de Compose no Easypanel:** adicionado `docker-compose.yml` na raiz com os serviços `team-amazon-api` e `team-amazon-worker`, além da variante `compose.easypanel.yml`, para painéis que não exibem campo de nome customizado. `docker compose config --quiet` e listagem dos dois serviços foram validados.
- **Guia Easypanel corrigido:** o passo de implantação agora aponta explicitamente para `compose.easypanel.yml` e inclui `/api/ops/preflight`; evidência: commit `f63cd62`.
- **Verificação mais recente:** `python -m pytest -q -m "not integration"` — 773 passed, 37 deselected; `npm test -- --run` — 78 passed; `npm run build` — concluído.
- As stories continuam marcadas como `partial`/`pending_review` quando ainda dependem de credenciais externas, validação humana ou ensaio de produção; a implementação local não é confundida com autorização real da Amazon.

---

## 1. Report Executivo: O que ainda falta implementar

Após a consolidação da Fase 0, da vertical da Fase 1 e da implementação dos itens **GAP-01 a GAP-04** (P0 local) e **GAP-07 a GAP-11** (P1 rotas órfãs na UI) — conectando os **38 endpoints** do backend em [api.py](../../src/team_amazon/api.py) com [api.ts](../../app/ui/api.ts) e painéis em `app/web/src/` — as lacunas restantes do projeto concentram-se em **4 frentes objetivas**:

### 1.1 Cobertura concluída localmente nesta entrega (P0, P1 e governança local P2/P3)
- **Regras de conhecimento (`SPEC-37` — MVP):** [KnowledgeRulesPanel.tsx](../../app/web/src/KnowledgeRulesPanel.tsx) conectado em `/configuracoes` + integração automática em `diagnose_product` ([api_service.py](../../src/team_amazon/api_service.py)).
- **Matriz de capacidades & Gate de piloto (`SPEC-03`/`SPEC-10` — MVP):** `/api/integrations/capabilities` e `/api/pilot/qualify` integrados em [IntegrationStatusPanel.tsx](../../app/web/src/IntegrationStatusPanel.tsx).
- **Casos manuais, criação/reatribuição de tarefas e revisão de propostas (`SPEC-02`/`SPEC-06`/`SPEC-19`/`SPEC-48`):** `POST /api/cases`, `POST /api/tasks`, `POST /api/tasks/{task_id}/reassign` e `POST /api/proposals/{proposal_id}/revision` integrados em [CaseLifecyclePanel.tsx](../../app/web/src/CaseLifecyclePanel.tsx), [TaskBoard.tsx](../../app/web/src/TaskBoard.tsx) e [main.tsx](../../app/web/src/main.tsx).
- **Upload e download autorizado de evidências (`SPEC-04`/`SPEC-42`/`US-47-02`):** `POST /api/evidences/upload` e `GET /api/evidences/{evidence_id}/download` (com checksum SHA-256 e bloqueio fail-closed para quarentena) no backend e UI em `/equipe`.
- **Fila persistente de agentes e ledger de uso IA (`GAP-05` — `SPEC-25`/`SPEC-26`):** tabela RLS `custom_amazonrobot.agent_jobs` ([003_runtime_governance.sql](../../src/team_amazon/migrations/003_runtime_governance.sql)), execução controlada via `SessionExecutor` respeitando `PauseBarrier`, gravação automática em `usage_events` e painel em [UsagePanel.tsx](../../app/web/src/UsagePanel.tsx).
- **Gestão dinâmica de acessos e autonomia persistente (`GAP-06` — `SPEC-01`/`SPEC-07`/`SPEC-22`):** tabelas RLS `access_grants` (token hash SHA-256 + revogação imediata) e `autonomy_rules`, endpoints `/api/access/grants*` e `/api/autonomy/rules*`, autenticação híbrida em `AuthorityStore` ([api.py](../../src/team_amazon/api.py)) e UI em [AccessGovernancePanel.tsx](../../app/web/src/AccessGovernancePanel.tsx).
- **Rotas P1 de UI conectadas (`SPEC-15`..`SPEC-18`, `SPEC-24`, `SPEC-46`):** Publicação assistida ([ExecutionPanel.tsx](../../app/web/src/ExecutionPanel.tsx)), Oferta/Cenários/Mudança Comercial ([EconomicPanel.tsx](../../app/web/src/EconomicPanel.tsx)), Personalização Custom ([CustomPanel.tsx](../../app/web/src/CustomPanel.tsx)), Orçamentos/Testes Limitados/Ads ([GrowthCampaignsPanel.tsx](../../app/web/src/GrowthCampaignsPanel.tsx)), Histórico de entrega ([NotificationsPanel.tsx](../../app/web/src/NotificationsPanel.tsx)) e atalhos do dossiê ([ConnectedActions.tsx](../../app/web/src/ConnectedActions.tsx)).
- **Operação, incidentes, backup/restore, acessibilidade e contratos externos (`GAP-12..15` — local):** tabelas `ops_incidents` e `ops_restore_gates`, sweep de retenção (`export_jobs`), [ops_backup_restore.ps1](../../scripts/ops_backup_restore.ps1), [OPERACAO_SEGURANCA_RUNBOOK.md](../../docs/OPERACAO_SEGURANCA_RUNBOOK.md), [A11Y_NVDA_VOICEOVER_CHECKLIST.md](../../docs/A11Y_NVDA_VOICEOVER_CHECKLIST.md), auditoria ARIA automatizada em [test_browser_e2e.py](../../tests/test_browser_e2e.py), matriz expandida em [connectors.py](../../src/team_amazon/connectors.py) e endpoints/UI de Saúde da Conta (`SPEC-27`) e Programas/Suporte (`SPEC-38`) em [AccountHealthPanel.tsx](../../app/web/src/AccountHealthPanel.tsx).

### 1.2 O que permanece dependente de Infraestrutura / Validação Humana / Credenciais Externas
- **Provedor LLM real & Worker assíncrono em daemon dedicado (`GAP-05` runtime distribuído):** execução atual roda sob demanda na chamada HTTP `/run` com especialistas locais determinísticos.
- **Infraestrutura de produção (`GAP-12` ops):** provisionamento real de Secret Manager (Vault/KMS), terminação TLS em proxy reverso e ensaio real com `pg_dump`/`pg_restore` em janela de homologação.
- **Leitor de tela humano (`GAP-13`):** execução manual assinada com NVDA/VoiceOver conforme checklist.
- **Credenciais e permissões externas reais (`GAP-14`/`GAP-15`):** papéis de escrita SP-API, tokens Amazon Ads API, SMTP/Webhook em produção e canal Seller Central Support.

---

## 2. Backlog Priorizado por Importância

### Prioridade P0 — Crítico para fechar o MVP (Fase 0/1) ponta a ponta

| ID | Entrega | Stories impactadas | Escopo técnico | Status |
|---|---|---|---|---|
| **GAP-01** | **Regras de Conhecimento na UI e no Diagnóstico** | `US-37-01..04`, `US-13-01..02` | Conectar `/api/rules`, `/revision`, `/retire` em `api.ts` + painel em `/configuracoes`; consultar regras vigentes/conflitantes dentro de `diagnose_product`. | **Implementado** (`KnowledgeRulesPanel.tsx`, `api_service.py`, `test_mvp_gaps_api.py`, Chrome E2E) |
| **GAP-02** | **Matriz de Capacidades e Gate do Piloto na UI** | `US-03-01`, `US-10-01..02`, `US-22-01` | Conectar `GET /api/integrations/capabilities` e `POST /api/pilot/qualify` em `IntegrationStatusPanel.tsx` / `/configuracoes`. | **Implementado** (`IntegrationStatusPanel.tsx`, `api.test.ts`, Chrome E2E) |
| **GAP-03** | **Abertura de Casos/Tarefas, Reatribuição e Revisão de Propostas** | `US-06-01..02`, `US-19-01..02`, `US-02-03`, `US-43-01..02`, `US-48-01..03` | Expor criação de caso/tarefa com `depends_on` em `/equipe`, endpoint/ação de reatribuição de tarefa, e submissão de nova revisão (`POST /api/proposals/{id}/revision`) após `changes_requested`. | **Implementado** (`CaseLifecyclePanel.tsx`, `TaskBoard.tsx`, `main.tsx`, `api.py`, `test_mvp_gaps_api.py`) |
| **GAP-04** | **Upload e Download Autorizado de Evidências** | `US-04-01..04`, `US-42-02..04`, `US-47-02` | Criar `POST /api/evidences/upload` (MIME/tamanho/checksum) e `GET /api/evidences/{id}/download` (fail-closed para `quarantined` e outro contexto) + UI em `/equipe` e `/aprovacoes`. | **Implementado** (`api.py`, `api_service.py`, `TaskBoard.tsx`, `test_mvp_gaps_api.py`) |
| **GAP-05** | **Fila Persistente de Agentes e Ledger Automático de Uso IA** | `US-25-01..04`, `US-26-01..04`, `US-10-02` | Criar tabela/fila de jobs de agentes no PostgreSQL, executor assíncrono controlado com `ToolGateway` e registro automático em `usage_events`. | **Implementado localmente** (`003_runtime_governance.sql`, `api_service.py`, `worker.py`, `compose.team-amazon.yml`, `UsagePanel.tsx`, `test_runtime_governance_api.py`, `test_agent_external_tools.py`); LLM real é opt-in por job. O ledger agora calcula estimativa somente com tarifas explícitas por 1.000 tokens (`TEAM_AMAZON_LLM_*_USD_PER_1K`); validação do preço efetivamente contratado com o provedor continua operacional |
| **GAP-06** | **Gestão Dinâmica de Usuários, Papéis e Autonomia Persistente** | `US-01-03..04`, `US-07-01..04`, `US-22-02..04` | Substituir/complementar `AUTHORITY_*_TOKEN` por tabela contextual de usuários, papéis e regras persistentes de autonomia com revogação imediata. | **Implementado** (`access_grants`, `autonomy_rules`, `AccessGovernancePanel.tsx`, `test_runtime_governance_api.py`, PG RLS) |

### Prioridade P1 — Fechamento de Fluxos Locais e Rotas Órfãs na UI

| ID | Entrega | Stories impactadas | Escopo técnico | Status |
|---|---|---|---|---|
| **GAP-07** | **Fluxo de Publicação Assistida na UI** | `US-15-04`, `US-08-02..04` | Conectar `/api/publications/prepare`, `GET /api/publications`, `/send`, `/reconcile` em `api.ts` e `ExecutionPanel.tsx`. | **Implementado** (`ExecutionPanel.tsx`, `api.ts`, `api.test.ts`) |
| **GAP-08** | **Oferta, Capacidade, Cenários e Mudança Comercial na UI** | `US-18-01..04`, `US-32-01..04`, `US-33-01..04` | Conectar `/offer-readiness`, `/pricing-scenarios` e `/commercial-change` no `EconomicPanel.tsx` (`/oferta`). | **Implementado** (`EconomicPanel.tsx`, `api.ts`, `api.test.ts`) |
| **GAP-09** | **Personalização / Amazon Custom completo na UI** | `US-17-01..04` *(fecha últimas `pending_review`)* | Criar `CustomPanel.tsx` conectando `/custom/readiness`, `/history`, `/proposals`, `/revision`, `/approve` e `/activation-check` em `/personalizacao`. | **Implementado** (`CustomPanel.tsx`, `main.tsx`, `api.test.ts`, Chrome E2E) |
| **GAP-10** | **Crescimento: Orçamentos, Testes Limitados e Monitoramento na UI** | `US-16-01..04`, `US-34-01..04`, `US-46-01..04` | Conectar `/api/budgets/*`, `/api/ads/limited-tests/*` e `/api/ads/exposure/report` em `/crescimento`. | **Implementado** (`GrowthCampaignsPanel.tsx`, `main.tsx`, `api.test.ts`) |
| **GAP-11** | **Histórico de Entrega de Notificações e Links no Dossiê** | `US-24-01..02`, `US-14-04` | Conectar `/api/notifications/{id}/delivery-history` em `NotificationsPanel.tsx` e adicionar navegação direta dos módulos do dossiê para `/diagnosticos`, `/listings`, `/oferta`. | **Implementado** (`NotificationsPanel.tsx`, `ConnectedActions.tsx`, `api.test.ts`) |

### Prioridade P2 — Operação, Hardening e Acessibilidade Manual

| ID | Entrega | Stories impactadas | Escopo técnico | Status |
|---|---|---|---|---|
| **GAP-12** | **Secret Manager, Política de Retenção e Ensaio de Restore** | `US-10-01..04`, `US-04-04` | Integrar cofre de segredos em produção, rotina formal de expurgo/retenção e teste documentado de backup/restore no schema `custom_amazonrobot`. | **Base local implementada** (`ops_backup_restore.ps1`, runbook, endpoints `/api/ops/*`, `OperationsPosturePanel.tsx`; falta cofre Vault/TLS de prod) |
| **GAP-13** | **Auditoria Manual com Leitor de Tela (NVDA/VoiceOver)** | `US-39-04`, `US-40-04`, `US-44-04` | Execução de checklist manual com leitor de tela real complementando a suíte Chrome CDP. | **Checklist + Auditoria ARIA automatizada prontos** (`A11Y_NVDA_VOICEOVER_CHECKLIST.md`, `test_browser_e2e.py`; falta assinatura humana NVDA/VoiceOver) |

### Prioridade P3 — Conectores Externos Reais (Bloqueados por Autorização/API)

| ID | Entrega | Stories impactadas | Escopo técnico | Status |
|---|---|---|---|---|
| **GAP-14** | **Conectores Amazon SP-API (Escrita, Direitos de Categoria, Relatórios Automáticos)** | `US-03-02..04`, `US-15-03`, `US-28-*`, `US-30-*` | Sincronização automática de relatórios de tráfego/sessões e submissão controlada de listings/ofertas após liberação de escrita. | **Implementação local pronta** (`connectors.py`, `sync_service.py`, snapshots/evidências, Listings Write controlado e reconciliação); execução externa segue bloqueada até flag, chaves AWS SigV4, papel SP-API e aprovação humana |
| **GAP-15** | **Amazon Ads API, Suporte Seller Central e Canais Externos** | `US-16-*`, `US-24-03/04`, `US-27-*`, `US-34-*`, `US-36-*`, `US-38-*` | Execução de campanhas Ads, coleta contínua de atribuição/gasto, envio de tickets de suporte e disparo e-mail/webhook/SMS. | **Contratos locais/UI (`AccountHealthPanel.tsx`, `connectors.py`) prontos; canais externos aguardam credenciais** |
