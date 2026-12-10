# Auditoria de Alinhamento: Implementação Atual vs. Projeto Conceitual & PRD/48 SPECs

**Data:** 10 de dezembro de 2026  
**Referências auditadas:**
- [TEAM_AMAZON_PROJETO_CONCEITUAL.md](../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md)
- [prd.md](../_reversa_docs/TEAM_AMAZON_PRD_SPECS_v1/_reversa_sdd/prd.md)
- [README.md (48 SPECs / 192 stories)](../_reversa_docs/TEAM_AMAZON_PRD_SPECS_v1/_reversa_sdd/sdd/README.md)
- [VALIDACAO.md](../_reversa_docs/TEAM_AMAZON_PRD_SPECS_v1/_reversa_sdd/planning/VALIDACAO.md)
- [BACKLOG_IMPLEMENTACAO.md](../_reversa_sdd/planning/BACKLOG_IMPLEMENTACAO.md)
- Código-fonte em `src/team_amazon/`, `app/` e `tests/`

---

## Parte 1 — Entrega Concluída dos Gaps 05, 06, 12, 13, 14 e 15

Antes da auditoria de alinhamento, foram implementados localmente os seis gaps solicitados, com validação ponta a ponta no banco PostgreSQL (`custom_amazonrobot`), backend FastAPI, UI React/TypeScript e navegador headless Chrome:

| Gap | Escopo entregue | Principais arquivos |
|---|---|---|
| **GAP-05** | Fila persistente `agent_jobs` com RLS, execução via `SessionExecutor` respeitando `PauseBarrier`, seleção dos especialistas de `AgentRegistry`, registro automático em `usage_events` (`cost=None, cost_status="unknown"` quando sem provedor de custo) e gestão na UI (`/equipe`) | [003_runtime_governance.sql](../src/team_amazon/migrations/003_runtime_governance.sql), [persistence.py](../src/team_amazon/persistence.py), [api_service.py](../src/team_amazon/api_service.py), [api.py](../src/team_amazon/api.py), [UsagePanel.tsx](../app/web/src/UsagePanel.tsx) |
| **GAP-06** | Tabela `access_grants` (hash SHA-256 + revogação imediata) e `autonomy_rules` com RLS, autenticação híbrida em `AuthorityStore`, simulação/revogação de regras e UI em `/configuracoes` | [003_runtime_governance.sql](../src/team_amazon/migrations/003_runtime_governance.sql), [api.py](../src/team_amazon/api.py), [AccessGovernancePanel.tsx](../app/web/src/AccessGovernancePanel.tsx) |
| **GAP-12** | Tabelas `ops_incidents` e `ops_restore_gates`, `assess_ops_posture`, rotas `/api/ops/*` (`posture`, `incidents/triage`, `restore-gate`, `retention/sweep`), painel operacional em `/configuracoes`, script de backup/restore com SHA-256 e guarda fail-closed, e runbook operacional | [connectors.py](../src/team_amazon/connectors.py), [OperationsPosturePanel.tsx](../app/web/src/OperationsPosturePanel.tsx), [ops_backup_restore.ps1](../scripts/ops_backup_restore.ps1), [OPERACAO_SEGURANCA_RUNBOOK.md](OPERACAO_SEGURANCA_RUNBOOK.md) |
| **GAP-13** | Checklist manual NVDA/VoiceOver (`US-39-04`, `US-40-04`, `US-44-04`) e auditoria ARIA automatizada via Chrome CDP verificando `hasNav`, `hasMain`, `h1Count`, controles sem label e botões sem nome | [A11Y_NVDA_VOICEOVER_CHECKLIST.md](A11Y_NVDA_VOICEOVER_CHECKLIST.md), [test_browser_e2e.py](../tests/test_browser_e2e.py) |
| **GAP-14 & GAP-15** | Matriz de capacidades expandida para 6 conectores em `GET /api/integrations/capabilities` (preservando compatibilidade de `items[0]`), avaliação de Saúde da Conta (`SPEC-27`) e Programas/Suporte (`SPEC-38`) no backend e UI em `/diagnosticos` | [connectors.py](../src/team_amazon/connectors.py), [api_service.py](../src/team_amazon/api_service.py), [AccountHealthPanel.tsx](../app/web/src/AccountHealthPanel.tsx), [main.tsx](../app/web/src/main.tsx) |

### Evidência de verificação executada após a última edição
- `python -m compileall -q src/team_amazon tests`: **exit code 0**.
- `Push-Location app/web; npm test -- --run; npm run build; Pop-Location`: **77 testes passando** (`tests/ui/api.test.ts`: 39; `tests/ui/domain.test.ts`: 38) e build `tsc -b && vite build` concluído (`59 modules`).
- `python -m pytest -q -m "not integration"`: **740 passed**, **36 deselected** (inclui `tests/test_runtime_governance_api.py` e `tests/test_browser_e2e.py` no Chrome CDP).
- `python -m pytest -q -m integration`: **36 passed**, **740 deselected** contra PostgreSQL real no schema `custom_amazonrobot` após aplicação automática da `003_runtime_governance.sql`.

---

## Parte 2 — Diagnóstico de Alinhamento ao Projeto Original e às 48 SPECs

### 2.1 O que já está sólido e aderente ao plano conceitual
1. **Isolamento contextual e banco com RLS (`SPEC-01`, `SPEC-02`, `SPEC-22`):** PostgreSQL no schema `custom_amazonrobot` com políticas de Row-Level Security nas tabelas de negócio e governança.
2. **Invariantes de segurança e verdade operacional:** `PauseBarrier`, `CompensationJournal`, `Redactor`, validação de upload/quarentena (`SPEC-04`), trilha de auditoria append-only e bloqueio explícito de fatos não observados (`unknown`/citação de evidência).
3. **Onboarding e fluxo assistido de listing (`SPEC-09`, `SPEC-15`, `SPEC-45`):** onboarding guiado, diagnóstico de produto com consulta a regras de conhecimento, proposta de listing com aprovação explícita (`draft -> approved -> applied/reconciled`) e rascunhos auxiliares via IA (`listing_ai.py` / `interview_ai.py`).

### 2.2 Desvios e lacunas críticas entre o código atual e o Projeto Original (`PROJETO_CONCEITUAL` + `SPEC-01..48`)

#### A. Defeito imediato de autenticação em `/api/dashboard` (quebra tokens do `GAP-06`)
- **Observado no código:** Em [api.py](../src/team_amazon/api.py#L1034-L1043), `AuthorityStore.authenticate` e `POST /api/session` já aceitam grants dinâmicos persistidos em `access_grants`, **mas** a rota `GET /api/dashboard` executa diretamente `authorities.load().principals[actor]` (linha `1040`), que lê apenas principais carregados de variáveis de ambiente (`AUTHORITY_*`).
- **Impacto:** qualquer usuário autenticado exclusivamente via `access_grants` recebe `KeyError` (HTTP `500`) ao abrir `/visao-geral`.

#### B. 21+ módulos de domínio órfãos (implementados em `src/team_amazon/`, desconectados da API/DB/UI)
O repositório contém mais de 60 arquivos Python em `src/team_amazon/`, porém grande parte da lógica pura nunca é importada por `api_service.py`, `api.py` ou `persistence.py`:
- **Totalmente desconectados do runtime HTTP/DB:** `ads_readiness.py`, `case_learning.py`, `case_lifecycle.py`, `catalog_quality.py`, `category_validation.py`, `components.py`, `diagnostic_review.py`, `experiment_decisions.py`, `integrations.py`, `listing_actions.py`, `listing_diff.py`, `listing_quality.py`, `listing_variations.py`, `metric_quality.py`, `metrics.py`, `models.py`, `publication_reconciliation.py`, `report_exports.py`, `shared_bridge.py`, `sync_service.py`, `ui_contracts.py`, `viability.py` (`analysis_quality.py` é usado apenas em `result_reports.py`).
- **Conectados apenas parcialmente:** `rules.py` (falta `validate_applicability`, `retrieve_rules`, `update_rule`), `experiments.py` (falta `draft_experiment`, `authorize_start`, `monitor_guardrails`), `account_health.py` (falta ciclo completo com evidências de performance), `programs_support.py` (faltam `compare_programs`, `review_support_dossier`, `record_support_event`), `pricing_scenarios.py` (falta `propose_price_limit`) e `offer_readiness.py` (falta `propose_operational_limits`).

#### C. Modelo conceitual colapsado em `products` + JSONB `evidences` (`SPEC-02`, `04`, `14`, `28`..`36`)
- **Projeto original:** separa claramente `Operation -> Account -> Marketplace -> Connection`, `CatalogItem (ASIN)` de `SellerOffer (SKU por conta/marketplace)`, `ListingVersion` nos **4 estados** (`observado`, `rascunho/proposto`, `aprovado`, `publicado/pendente`), `Asset` (imagens, vídeos, A+ com histórico), `ProductFact` (validado/contestado), `Hypothesis`, `VerificationRecord`, `CostModel`, `Campaign`, `Experiment`, `MetricSeries` e sessões/planos do orquestrador.
- **Código atual:** as migrations `001`..`003` somam 26 tabelas (`schema_migrations`, 19 de domínio/auditoria, `onboarding_sessions` e 5 de governança), mas quase todas as entidades ricas (ofertas, fatos econômicos, relatórios de negócio, diagnósticos de variação, ativos visuais, experimentos e planos) são serializadas dentro da tabela genérica `evidences` (JSONB). Não há entidades relacionais independentes para `operations`, `accounts`, `marketplaces`, `catalog_items`, `seller_offers`, `listing_versions` em 4 estados ou `assets`.

#### D. Contexto único preso a variáveis de ambiente (`SPEC-01`, `SPEC-22`, `SPEC-39`)
- **Projeto original:** operação multiempresa/multiconta/multimarketplace com isolamento estrito por `operation_id`, `account_id` e `marketplace_id`, cadastro e troca dinâmica na UI.
- **Código atual:** `/api/session` e `/api/context` derivam um único contexto fixo de `CONTROL_TOWER_PROJECT_ID`, `AMAZON_SP_API_SELLER_ID` e `AMAZON_MARKETPLACE_ID`; não existe CRUD relacional nem seletor dinâmico multi-conta/multi-marketplace alimentado pelo banco.

#### E. Orquestrador em memória e especialistas determinísticos sem LLM/ferramentas (`SPEC-25`..`38`)
- **Orquestrador ([core.py](../app/orchestrator/core.py)):** mantém `self.commands` e `self.plans` apenas em memória RAM (`dict`), usa classificação por palavras-chave (`_classify` / `_default_tasks`) e não consulta o PostgreSQL para memória de decisões, conflitos entre áreas ou histórico de casos. A conversa em `api_service.converse()` delega para `interview_ai.advise_operation` em vez de montar planos multi-especialistas com resolução de conflitos (`SPEC-25`).
- **Especialistas ([specialists.py](../app/agents/specialists.py)):** as 12 classes são regras determinísticas locais sobre dicionários em memória (ex.: `MarketAgent` retorna `"ranking": "fixture_only"`), sem chamadas reais a provedor LLM, sem consultas SQL contextuais e sem ferramentas registradas no `ToolGateway`.
- **Fila e painel de agentes (`UsagePanel.tsx` / `api_service.py`):** `run_agent_job` executa de forma síncrona durante a requisição HTTP `/run` e grava `cost=None` (`cost_status="unknown"`). Além disso, o seletor de especialidade em [UsagePanel.tsx](../app/web/src/UsagePanel.tsx) expõe apenas 6 especialidades (`catalog`, `content`, `finance`, `ads`, `health`, `programs`), deixando de fora `market`, `custom`, `logistics`, `intelligence`, `experiments` e `rules`.
- **Módulos ainda congelados no Dossiê:** em [api_service.py](../src/team_amazon/api_service.py#L946-L948), `get_product_dossier()` continua retornando `"state": "disabled"` e `"explanation": "module_frozen_until_phase_2_3"` para `custom`, `logistics` e `ads`.

#### F. Motor de autonomia e conectores externos em estado parcial/simulado (`SPEC-03`, `07`, `08`, `10`, `24`)
- **Autonomia (`SPEC-07`):** regras persistentes elegíveis atravessam `ApprovalService`, preparação e envio no endpoint autônomo, com barreira de pausa, teto financeiro, hash exato do payload e `autonomy_rule_id` auditável. A regra não concede por si só capacidade externa: Listings Write continua submetido ao gate SP-API, `execute_external`, aprovação e reconciliação.
- **Conectores externos reais:** existem clientes HTTP reais apenas para LWA + SP-API Listings read (`amazon_read.py`), Product Type Definitions schema (`amazon_schema.py`) e OpenAI Responses (`listing_ai.py`, `interview_ai.py`). Faltam clientes reais e agendadores para:
  - SP-API Reports API (sessões, page views, Buy Box, pedidos) + `CheckpointSync` em daemon;
  - SP-API Catalog Search / Product Pricing (concorrentes, preços e Buy Box);
  - SP-API Listings/Feeds write com publicação assistida e reconciliação automática (`publication_reconciliation.py`);
  - Amazon Ads API (leitura de campanhas/gasto/ACoS/ROAS e escrita com orçamento/regras de parada);
  - Envio externo de notificações (SMTP/Webhook/SMS, digest e quiet hours);
  - Submissão/acompanhamento real de casos no Seller Central Support.
- **Hardening de infraestrutura (`SPEC-04`, `SPEC-10`):** `LoopGuard` e isolamento de operação agora são aplicados no `SessionExecutor`/`ToolGateway`; aplicação sistemática de `Redactor` em toda escrita de log/auditoria, armazenamento externo de binários com quarentena/antivírus real e KMS/Vault externo continuam pendentes para ambiente produtivo.

#### G. Arquitetura da interface web, componentes e dossiê de 12 áreas (`SPEC-09`, `11`..`24`, `39`..`48`)
- **Navegação vs. 8 áreas canônicas (`SPEC-11`, `SPEC-39`):** [main.tsx](../app/web/src/main.tsx#L39-L44) usa 14 rotas planas sem subrotas de detalhe/deep-link (`/produtos/:id`, `/diagnosticos/:caseId`, etc.).
- **Shell global e conversa ubíqua (`SPEC-23`, `SPEC-39`):** não há seletor global de **período** no cabeçalho nem painel/drawer persistente do Orquestrador acessível em qualquer tela.
- **Visualização analítica e exportações (`SPEC-12`, `SPEC-21`, `SPEC-40`):** [package.json](../app/web/package.json) possui apenas React 19 + Vite (sem biblioteca de gráficos). Visão Geral e Relatórios ainda não renderizam séries temporais (receita, conversão, margem, Ads) nem geram arquivos reais PDF/XLSX (usando `report_exports.py`).
- **Central de Produto e Amazon Custom (`SPEC-14`, `SPEC-17`):** o dossiê precisa destravar as 12 áreas com navegação fluida, editor de atributos orientado pelo schema PTD (`amazon_schema.py`), gestão visual completa de imagens/vídeos/A+ e — no `CustomPanel.tsx` (`US-17-04`) — construtor visual de opções/regras mais **pré-visualização fiel da experiência do comprador na Amazon** (atualmente [CustomPanel.tsx](../app/web/src/CustomPanel.tsx) opera com dados de payload fixos/textuais).
- **Profundidade dos componentes `SPEC-39..48`:** `DataTable` (`SPEC-41`, falta paginação com cursor no servidor e ações em lote), `EvidenceViewer` (`SPEC-42`, falta pré-visualização binária rica e destaque de trecho), `VersionComparator` (`SPEC-43`, falta diff estruturado campo a campo e alerta automático de *staleness*), `AuditTimelinePanel` (`SPEC-44`, falta agrupamento por dia e streaming em tempo real), `ValidatedForm` (`SPEC-47`, falta formulário dinâmico PTD + merge de conflito) e `TaskBoard` (`SPEC-48`, falta quadro Kanban interativo por status, inspetor visual de `depends_on` e prioridade).

---

## Parte 3 — Plano Priorizado para Alinhar 100% ao Projeto Original

### P0 — Correções imediatas e fechamento do núcleo de runtime
1. **Corrigir `/api/dashboard` para `access_grants`:** substituir `authorities.load().principals[actor]` em [api.py](../src/team_amazon/api.py#L1040) por resolução de papéis vinda de `context_auth` (cobrindo tokens de env e grants do banco), com teste automatizado dedicado.
2. **Completar especialidades e destravar módulos do Dossiê:** expor as **12 especialidades** no `UsagePanel.tsx` / `AgentRegistry` e remover o congelamento estático `"module_frozen_until_phase_2_3"` em `get_product_dossier` ([api_service.py](../src/team_amazon/api_service.py#L946-L948)), refletindo o estado real de `custom`, `logistics` e `ads`.
3. **Ligar módulos Python órfãos de núcleo no `api_service.py`:** integrar `catalog_quality.py`, `listing_quality.py`, `listing_diff.py`, `listing_actions.py`, `listing_variations.py`, `publication_reconciliation.py`, `diagnostic_review.py`, `case_lifecycle.py`, `case_learning.py`, `viability.py`, `experiment_decisions.py`, `report_exports.py` e completar `rules.py` (`retrieve_rules` / `validate_applicability` / `update_rule`).

### P1 — Modelo Relacional Completo, Multi-Contexto Real e Autonomia Executável
4. **Migration `004` — Normalização das entidades conceituais (`SPEC-01`, `02`, `14`, `28`..`36`):** criar tabelas RLS dedicadas para `operations`, `accounts`, `marketplaces`, `connections`, `catalog_items` (ASIN), `seller_offers` (SKU por conta/marketplace), `listing_versions` (4 estados explícitos), `assets`, `product_facts`, `hypotheses`, `verification_records`, `cost_models`, `campaigns`, `experiments` e `metric_series`, migrando leituras críticas de `evidences` JSONB.
5. **Gestão Multi-Conta / Multi-Marketplace dinâmica (`SPEC-01`, `SPEC-22`):** substituir contexto fixo de env por CRUD e seleção multi-contexto autenticada no Postgres.
6. **Motor real de Autonomia (`SPEC-07`) — implementado localmente:** `autonomy_rules` conectado ao `ApprovalService` e `prepare_execution`/`send_execution`, com modo autônomo restrito por domínio, teto financeiro, pausa global, hash exato do payload e registro obrigatório de `autonomy_rule_id` na auditoria; execução externa permanece sujeita aos gates do conector.

### P2 — Orquestrador Persistente, IA com Ferramentas e Worker em Background
7. **Orquestrador persistente e planejador DAG (`SPEC-25`):** persistir sessões, planos, passos e conflitos inter-áreas no PostgreSQL, integrando LLM no planejamento com consulta prévia à memória de regras/decisões.
8. **Especialistas reais com `ToolGateway` + `LoopGuard` + Ledger de Custo real (`SPEC-25`..`38`):** ferramentas autorizadas (SQL contextual, SP-API/Ads read, calculadoras financeiras) são roteadas com plano padrão read-only, o `LoopGuard` limita cada execução e o ledger calcula tarifa somente quando configurada; validação do preço efetivamente contratado com o provedor e credenciais externas continuam operacionais.

### P3 — Conectores Externos de Produção e Hardening Operacional
9. **Sync SP-API Reports + Catalog/Pricing + Listings Write (`SPEC-03`, `08`, `15`, `28`..`30`):** habilitar ingestão periódica via `sync_service.py` (`CheckpointSync`) e publicação assistida real com reconciliação pós-envio.
10. **Amazon Ads API, Notificações Externas e Support (`SPEC-16`, `24`, `27`, `34`, `38`):** conectores reais Ads (leitura + orçamento/stop rules), dispatcher SMTP/Webhook/SMS com quiet hours/digest, e tracking de casos no Seller Central.
11. **Hardening de Produção (`SPEC-04`, `10`):** object storage + antivírus real para uploads, Secret Manager (Vault/KMS), aplicação sistemática de `Redactor`, TLS em proxy reverso, teste real de `ops_backup_restore.ps1` e assinatura humana do checklist NVDA/VoiceOver (`GAP-13`).

### P4 — Evolução de UX para Paridade Completa (`SPEC-11`..`24`, `39`..`48`)
12. **Arquitetura de 8 áreas + deep-links + seletor de período + drawer persistente do Orquestrador (`SPEC-11`, `23`, `39`).**
13. **Central de Produto completa e Amazon Custom visual (`SPEC-14`, `17`, `15`, `31`):** 12 áreas navegáveis no dossiê, editor PTD guiado por schema, gestão de mídia (imagens/vídeos/A+) e **prévia interativa do comprador** para personalização Amazon Custom (`US-17-04`).
14. **Gráficos temporais, exportação PDF/XLSX e componentes avançados (`SPEC-12`, `21`, `40`..`48`):** adicionar gráficos na Visão Geral/Relatórios, geração real de PDF/XLSX via `report_exports.py`, Kanban interativo no `TaskBoard`, diff campo-a-campo com alerta de staleness no `VersionComparator`, paginação no servidor e pré-visualização binária em `EvidenceViewer`.

## Atualização de verificação — 10 de dezembro de 2026

A auditoria de alinhamento foi revalidada contra o código e os testes atuais. Alguns itens da seção 2.2 já haviam sido implementados depois da redação inicial deste documento:

- **Autenticação do dashboard:** `GET /api/dashboard` usa o `AuthorizationService` devolvido por `context_auth_with_service` e resolve as roles do ator dinamicamente; grants persistidos em `access_grants` não dependem de `authorities.load().principals`. Evidência: `src/team_amazon/api.py` e `tests/test_runtime_governance_api.py`.
- **Especialidades:** `UsagePanel.tsx` expõe as 12 especialidades (`catalog`, `content`, `market`, `custom`, `logistics`, `finance`, `ads`, `health`, `programs`, `intelligence`, `experiments`, `rules`), e o `AgentRegistry`/`run_agent_job` mantém seleção versionada e escopada.
- **Módulos do dossiê:** `get_product_dossier()` agora informa `available`/`waiting_data` para `custom`, `logistics` e `ads`; o texto `module_frozen_until_phase_2_3` não existe mais no runtime.
- **Modelo relacional:** a migration `004_conceptual_domain.sql` já cria as entidades conceituais principais; `005_external_snapshots.sql` e `006_context_discovery.sql` complementam snapshots externos e descoberta contextual.
- **Orquestração persistente:** sessões/planos são gravados em `orchestrator_sessions`/`orchestrator_plans`, exibidos pelo `OrchestratorDrawer` e ligados ao fluxo de conversa.
- **Conectores:** há clientes reais ou controlados para Reports, Catalog/Pricing, Listings Write, Ads, notificações e suporte; todos permanecem protegidos por credenciais, contexto, política e autorização explícita.

As lacunas que continuam verdadeiramente abertas são as de ambiente externo: credenciais/papéis de produção Amazon, execução humana NVDA/VoiceOver, cofre KMS/Vault/TLS real e ensaios de backup/restore em janela operacional. O ledger de stories é mantido separadamente em [`STORY_STATUS.md`](../_reversa_sdd/implementation/STORY_STATUS.md), atualmente com `192 partial` e nenhuma story sem auditoria de evidência.
