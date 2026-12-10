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

#### B. Módulos de domínio: itens históricos já conectados e limites ainda reais
O repositório contém mais de 60 arquivos Python em `src/team_amazon/`, porém grande parte da lógica pura nunca é importada por `api_service.py`, `api.py` ou `persistence.py`:
- **Já conectados no runtime local:** regras de conhecimento (`retrieve_rules`/aplicabilidade), experimentos e decisões, saúde da conta, programas/suporte, pricing/oferta, ciclo de casos, publicação assistida, Ads readiness/monitoramento, catálogo/qualidade, dossiê e sincronizações SP-API. As rotas correspondentes e os painéis web têm cobertura de contrato e integração local.
- **Limites que permanecem:** alguns módulos continuam deliberadamente em modo de proposta/observação até haver evidência externa, aprovação humana e credenciais de escrita; isso não é uma desconexão do runtime.
- **Exportações:** o servidor gera JSON, CSV, XLSX, HTML e PDF válido a partir de exportações autorizadas, sempre preservando checksum, escopo e expiração.

#### C. Modelo conceitual colapsado em `products` + JSONB `evidences` (`SPEC-02`, `04`, `14`, `28`..`36`)
- **Projeto original:** separa claramente `Operation -> Account -> Marketplace -> Connection`, `CatalogItem (ASIN)` de `SellerOffer (SKU por conta/marketplace)`, `ListingVersion` nos **4 estados** (`observado`, `rascunho/proposto`, `aprovado`, `publicado/pendente`), `Asset` (imagens, vídeos, A+ com histórico), `ProductFact` (validado/contestado), `Hypothesis`, `VerificationRecord`, `CostModel`, `Campaign`, `Experiment`, `MetricSeries` e sessões/planos do orquestrador.
- **Código atual:** as migrations `001`..`003` formam o núcleo de domínio/auditoria e governança; as migrations `004_conceptual_domain.sql`, `005_external_snapshots.sql` e `006_context_discovery.sql` já acrescentam entidades relacionais para `operations`, `accounts`, `marketplaces`, `connections`, `catalog_items`, `seller_offers`, `listing_versions`, `assets`, séries métricas, snapshots externos e descoberta de contextos. Algumas cargas históricas e evidências continuam deliberadamente em JSONB para preservar proveniência e compatibilidade; a migração completa de todos os relatórios ricos para tabelas normalizadas ainda não é necessária para o fluxo operacional atual.

#### D. Contexto único preso a variáveis de ambiente (`SPEC-01`, `SPEC-22`, `SPEC-39`)
- **Projeto original:** operação multiempresa/multiconta/multimarketplace com isolamento estrito por `operation_id`, `account_id` e `marketplace_id`, cadastro e troca dinâmica na UI.
- **Código atual:** `/api/session` e `/api/context` derivam um único contexto fixo de `CONTROL_TOWER_PROJECT_ID`, `AMAZON_SP_API_SELLER_ID` e `AMAZON_MARKETPLACE_ID`; não existe CRUD relacional nem seletor dinâmico multi-conta/multi-marketplace alimentado pelo banco.

#### E. Orquestrador em memória e especialistas determinísticos sem LLM/ferramentas (`SPEC-25`..`38`)
- **Orquestrador ([core.py](../app/orchestrator/core.py)):** mantém `self.commands` e `self.plans` apenas em memória RAM (`dict`), usa classificação por palavras-chave (`_classify` / `_default_tasks`) e não consulta o PostgreSQL para memória de decisões, conflitos entre áreas ou histórico de casos. A conversa em `api_service.converse()` delega para `interview_ai.advise_operation` em vez de montar planos multi-especialistas com resolução de conflitos (`SPEC-25`).
- **Especialistas ([specialists.py](../app/agents/specialists.py)):** as 12 classes determinísticas continuam sendo o fallback auditável; jobs podem habilitar o provedor LLM de forma opt-in. Nesse modo, o LLM recebe somente fatos autorizados do job, contexto do marketplace e observações read-only do `ToolGateway`, sem controles de execução ou chaves.
- **Fila e painel de agentes (`UsagePanel.tsx` / `api_service.py`):** `run_agent_job` executa de forma síncrona durante a requisição HTTP `/run` e grava `cost=None` (`cost_status="unknown"`). Além disso, o seletor de especialidade em [UsagePanel.tsx](../app/web/src/UsagePanel.tsx) expõe apenas 6 especialidades (`catalog`, `content`, `finance`, `ads`, `health`, `programs`), deixando de fora `market`, `custom`, `logistics`, `intelligence`, `experiments` e `rules`.
- **Módulos do Dossiê:** `get_product_dossier()` já retorna `available` ou `waiting_data` para `custom`, `logistics` e `ads`; ausência de evidência é reportada como dado pendente, não como módulo congelado.

#### F. Motor de autonomia e conectores externos controlados (`SPEC-03`, `07`, `08`, `10`, `24`)
- **Autonomia (`SPEC-07`):** regras persistentes elegíveis atravessam `ApprovalService`, preparação e envio no endpoint autônomo, com barreira de pausa, teto financeiro, hash exato do payload e `autonomy_rule_id` auditável. A regra não concede por si só capacidade externa: Listings Write continua submetido ao gate SP-API, `execute_external`, aprovação e reconciliação.
- **Conectores externos implementados localmente:** LWA, SP-API Listings read/write controlado, Reports com `CheckpointSync`, Catalog/Pricing, Product Type Definitions, Amazon Ads read e mutações de orçamento protegidas, notificações com política de entrega e OpenAI Responses. O worker persistente já agenda Reports, Ads e Catalog/Pricing de forma opt-in, idempotente e sem mutação por padrão.
- **Dependências externas ainda abertas:** liberação de papéis/chaves reais da Amazon, reconciliação de publicação em conta real, canais SMTP/Webhook/SMS em produção e submissão/acompanhamento real de casos no Seller Central Support.
- **Hardening de infraestrutura (`SPEC-04`, `SPEC-10`):** `LoopGuard` e isolamento de operação agora são aplicados no `SessionExecutor`/`ToolGateway`; aplicação sistemática de `Redactor` em toda escrita de log/auditoria, armazenamento externo de binários com quarentena/antivírus real e KMS/Vault externo continuam pendentes para ambiente produtivo.

#### G. Arquitetura da interface web, componentes e dossiê de 12 áreas (`SPEC-09`, `11`..`24`, `39`..`48`)
- Atualização: a grade de produtos usa paginação por cursor persistida e arquivamento em lote governado por versões esperadas; a timeline de auditoria oferece atualização automática opcional a cada 30 segundos e streaming SSE autenticado, limitado a 60 segundos, com snapshot somente quando houver mudança; o `EvidenceViewer` reproduz imagens/PDF/áudio/vídeo e agora mostra JSON/CSV/texto em bloco seguro limitado a 100 mil caracteres, destaca termos explicitamente fornecidos pela fonte e mostra localizadores de página/linha/seção/offset/âncora quando informados; o formulário dinâmico de listing renderiza campos obrigatórios do schema e prepara rascunho revisável sem publicação; o domínio, a API e a UI agora oferecem merge three-way explícito de rascunhos: alterações disjuntas são reaplicadas na revisão atual e conflitos retornam base/local/servidor para escolha humana, sem sobrescrita silenciosa. Permanecem formatos binários especializados e validação externa.
- **Navegação vs. 8 áreas canônicas (`SPEC-11`, `SPEC-39`):** as rotas principais e deep-links de produto/caso já são interpretados por `main.tsx`; permanecem oportunidades de detalhamento visual em algumas áreas.
- **Shell global e conversa ubíqua (`SPEC-23`, `SPEC-39`):** o cabeçalho já possui seletor global de **período** e drawer persistente do Orquestrador; a cobertura contextual pode continuar sendo expandida para telas secundárias.
- **Visualização analítica e exportações (`SPEC-12`, `SPEC-21`, `SPEC-40`):** `MetricsChartPanel` já renderiza séries observadas de sessões, visualizações, pedidos, receita, conversão, margem e indicadores Ads (ACOS/ROAS) em SVG acessível; agregações históricas mais ricas continuam dependentes de dados reais. As exportações autorizadas já geram JSON, CSV, XLSX, HTML e PDF válido.
- **Central de Produto e Amazon Custom (`SPEC-14`, `SPEC-17`):** o dossiê precisa destravar as 12 áreas com navegação fluida, editor de atributos orientado pelo schema PTD (`amazon_schema.py`) e gestão visual completa de imagens/vídeos/A+; o `CustomPanel.tsx` já possui construtor visual de opções/regras e prévia SVG acessível da experiência do comprador (`US-17-04`), faltando apenas validação contra a renderização real da Amazon Custom.
- **Profundidade dos componentes `SPEC-39..48`:** `DataTable` (`SPEC-41`, paginação por cursor persistida, exposta no endpoint, cliente API e grade conectada; arquivamento em lote com versões esperadas, autorização e relatório de conflitos implementado), `EvidenceViewer` (`SPEC-42`, preview contextual autorizado para imagens/PDF/texto/áudio/vídeo, destaque de trechos e localizadores informados pela fonte), `VersionComparator` (`SPEC-43`, diff campo a campo, alerta de estado e revalidação automática ao abrir implementados), `AuditTimelinePanel` (`SPEC-44`, agrupamento por dia, atualização automática e streaming SSE autenticado implementados), `ValidatedForm` (`SPEC-47`, formulário dinâmico PTD e merge three-way de domínio, API e UI implementados; conflitos exigem escolha explícita) e `TaskBoard` (`SPEC-48`, Kanban por status, prioridade, dependências, ações, permissões, drag-and-drop governado e movimentação por teclado implementados).

---

## Parte 3 — Plano Priorizado para Alinhar 100% ao Projeto Original

### P0 — Correções imediatas e fechamento do núcleo de runtime
1. **Corrigir `/api/dashboard` para `access_grants`:** substituir `authorities.load().principals[actor]` em [api.py](../src/team_amazon/api.py#L1040) por resolução de papéis vinda de `context_auth` (cobrindo tokens de env e grants do banco), com teste automatizado dedicado.
2. **[Resolvido localmente] Completar especialidades e destravar módulos do Dossiê:** as **12 especialidades** estão expostas no `UsagePanel.tsx` / `AgentRegistry` e `get_product_dossier` reflete `custom`, `logistics` e `ads` como `available`/`waiting_data`.
3. **[Resolvido localmente] Ligar módulos Python órfãos de núcleo no `api_service.py`:** `catalog_quality.py`, `listing_quality.py`, `listing_diff.py`, `listing_actions.py`, `listing_variations.py`, `publication_reconciliation.py`, `diagnostic_review.py`, `case_lifecycle.py`, `case_learning.py`, `viability.py`, `experiment_decisions.py`, `report_exports.py` e `rules.py` estão cobertos pelas rotas e testes locais; permanecem apenas validações externas e profundidade de UX.
4. **[Resolvido localmente] Escopo explícito de casos:** casos agora persistem produtos, período e referências de evidência no schema `custom_amazonrobot`, com validação contextual, idempotência na API e formulário no dashboard.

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
14. **Métricas adicionais e componentes avançados (`SPEC-12`, `21`, `40`..`48`):** métricas de conversão, margem e Ads, o Kanban governado do `TaskBoard`, o preview contextual do `EvidenceViewer`, a paginação por cursor da `DataTable`, o arquivamento em lote governado e a revalidação automática do `VersionComparator` já estão implementados localmente; permanecem suporte visual a formatos adicionais e streaming SSE da auditoria. A geração de PDF/XLSX já está implementada.

## Atualização de verificação — 10 de dezembro de 2026

Desde a redação inicial acima, a `DataTable` foi conectada à paginação por cursor e ao arquivamento em lote governado; a timeline recebeu atualização automática opcional e streaming SSE autenticado com encerramento controlado; o `EvidenceViewer` ganhou localizadores ricos (`seção`, `offset` e `âncora`) além de página/linha e preview textual seguro para JSON/CSV; e propostas ganharam endpoint e UI de merge three-way com resolução explícita de conflitos. Permanecem formatos binários especializados e validações contra renderizações externas.

A auditoria de alinhamento foi revalidada contra o código e os testes atuais. Alguns itens da seção 2.2 já haviam sido implementados depois da redação inicial deste documento:

- **Autenticação do dashboard:** `GET /api/dashboard` usa o `AuthorizationService` devolvido por `context_auth_with_service` e resolve as roles do ator dinamicamente; grants persistidos em `access_grants` não dependem de `authorities.load().principals`. Evidência: `src/team_amazon/api.py` e `tests/test_runtime_governance_api.py`.
- **Especialidades:** `UsagePanel.tsx` expõe as 12 especialidades (`catalog`, `content`, `market`, `custom`, `logistics`, `finance`, `ads`, `health`, `programs`, `intelligence`, `experiments`, `rules`), e o `AgentRegistry`/`run_agent_job` mantém seleção versionada e escopada.
- **Módulos do dossiê:** `get_product_dossier()` agora informa `available`/`waiting_data` para `custom`, `logistics` e `ads`; o texto `module_frozen_until_phase_2_3` não existe mais no runtime.
- **Modelo relacional:** a migration `004_conceptual_domain.sql` já cria as entidades conceituais principais; `005_external_snapshots.sql` e `006_context_discovery.sql` complementam snapshots externos e descoberta contextual.
- **Orquestração persistente:** sessões/planos são gravados em `orchestrator_sessions`/`orchestrator_plans`, exibidos pelo `OrchestratorDrawer` e ligados ao fluxo de conversa. Cada tarefa planejada agora é materializada, com chave idempotente, em `agent_jobs` para execução pelo worker persistente; o claim SQL respeita dependências DAG e só libera um job após os predecessores concluírem. O despacho para especialistas remotos/provedores externos continua condicionado à configuração operacional.
- **Conectores:** há clientes reais ou controlados para Reports, Catalog/Pricing, Listings Write, Ads, notificações e suporte; todos permanecem protegidos por credenciais, contexto, política e autorização explícita.
- **Leitura Amazon verificada:** o conector Listings Items e o endpoint autenticado `POST /api/integrations/verify` foram executados com o ambiente atual, retornando 15 itens, sem mutação externa e com auditoria persistida. Evidência: [`AMAZON_READ_VERIFICATION.md`](AMAZON_READ_VERIFICATION.md). Isso não libera escrita nem substitui validação de Reports, Catalog/Pricing, Ads ou publicação.
- **Catalog/Pricing verificado parcialmente:** no contexto Amazon configurado, 15 ASINs válidos foram encontrados; Catalog Items retornou `observed` pelo endpoint HTTP autenticado e por uma execução limitada do worker, com snapshot/evidência/auditoria persistidos. Pricing retornou `amazon_access_denied`; contextos de teste com ASIN inválido continuam protegidos pelo worker. Evidência: [`AMAZON_CATALOG_PRICING_VERIFICATION.md`](AMAZON_CATALOG_PRICING_VERIFICATION.md). Pricing permanece pendente de autorização.
- **Amazon Ads diagnosticado:** a chamada somente leitura foi bloqueada antes do request porque o runtime não possui o conjunto completo de credenciais Ads; nenhuma mutação externa ocorreu. Evidência: [`AMAZON_ADS_VERIFICATION.md`](AMAZON_ADS_VERIFICATION.md). A leitura de campanhas continua pendente de configuração no serviço do worker.
- **Amazon Reports verificado parcialmente:** a listagem retorna `observed` quando `AMAZON_SP_API_REPORT_TYPE` está configurado; sem esse tipo a Amazon retorna HTTP 400. No contexto atual não há relatório concluído, então a leitura retorna `waiting_data`, sem mutação externa. Evidência: [`AMAZON_REPORTS_VERIFICATION.md`](AMAZON_REPORTS_VERIFICATION.md). A sincronização contínua permanece pendente de dados concluídos.
- **Prévia de reconciliação:** o dashboard e a API agora permitem comparar a próxima página Listings Items com produtos persistidos, exibindo conflitos SKU/ASIN sem gravar produtos ou checkpoints. Evidência: [`AMAZON_IMPORT_PREVIEW.md`](AMAZON_IMPORT_PREVIEW.md).
- **Verificação unificada:** `POST /api/integrations/verify` agora cobre Listings Items, Catalog, Pricing e Reports no mesmo contrato autenticado; o contexto real confirmou Catalog, isolou Pricing HTTP 403 e identificou Reports como `waiting_data`. Evidência: [`AMAZON_INTEGRATION_VERIFY.md`](AMAZON_INTEGRATION_VERIFY.md).
- **Dashboard de integrações:** a tela de Configurações expõe testes separados para Listings, Catalog, Pricing, Reports e Ads e apresenta o status/HTTP de cada provedor sem liberar escrita.
- **Amazon Ads no verificador:** o mesmo dashboard e endpoint agora distinguem a ausência de credenciais Ads (`ads_credentials_missing`) de falhas de campanhas, sem executar mutações.
- **Evidência de verificação:** verificações HTTP agora persistem uma evidência operacional redigida e vinculam seu `evidence_id` à auditoria, permitindo histórico sem armazenar payloads externos.
- **Readiness operacional:** `GET /api/ready` falha fechado quando o banco ou a configuração crítica de leitura estão ausentes; os healthchecks de `compose.team-amazon.yml` e `compose.easypanel.yml` usam esse endpoint, enquanto `/api/health` permanece como liveness.
- **Descoberta do worker:** o daemon preserva contextos ativos persistidos e também inclui o contexto completo definido no `.env` quando ele ainda não está registrado no banco, evitando ignorar a conta Amazon configurada.
- **Regras e conhecimento contextualizado:** SPEC-37 foi auditada como aceita localmente: registro autenticado por contexto, fonte/escopo obrigatórios, versionamento, contradições, invalidação, reavaliação de decisões e recuperação com referências estão cobertos por API, persistência e testes de integração; não há dependência externa pendente neste domínio.
- **Workflow de tarefas:** criação HTTP agora aceita idempotência, a persistência rejeita dependências inexistentes/cíclicas antes do insert e transições continuam exigindo versão/evidência; visualização browser do DAG e o contrato completo de escopo do caso ainda são pendências explícitas.
- **Secrets no Compose:** os Compose files carregam o `.env` como `format: raw`; a execução local documentada usa `COMPOSE_DISABLE_ENV_FILE=1` para impedir que tokens com `$` sejam interpolados antes do carregamento literal.

As lacunas que continuam verdadeiramente abertas são as de ambiente externo: credenciais/papéis de produção Amazon, execução humana NVDA/VoiceOver, cofre KMS/Vault/TLS real, validação da prévia contra a UI real da Amazon Custom e ensaios de backup/restore em janela operacional. O ledger de stories é mantido separadamente em [`STORY_STATUS.md`](../_reversa_sdd/implementation/STORY_STATUS.md), atualmente com `36 accepted` e `156 partial` (192 stories no total); todas as stories possuem auditoria de evidência, mas as parciais ainda têm critérios externos ou de aceitação pendentes.
