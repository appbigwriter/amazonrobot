# Evidência de Lote Delegado — UI, Acessibilidade, Paginação, Downloads e Testes

**Branch:** `codex/delegated-ui-stories`  
**Base:** `fe0d0bd` (`docs: add delegation brief for isolated stories`)  
**Escopo:** 18 stories (`US-20-02`, `US-20-04`, `US-21-04`, `US-39-01..03`, `US-40-01..02`, `US-41-01..04`, `US-42-01..04`, `US-44-01..02`), restrito à UI, contratos locais de visualização, acessibilidade, testes de componente e testes E2E no Chromium. Sem alterações em migrations, RLS, workers, orquestrador ou contratos públicos de backend.

## Alterações por grupo de stories

### 1. Decisões, histórico e exportação (`US-20-02`, `US-20-04`, `US-21-04`)
- **`US-20-02`**: [domain.ts](../../app/ui/domain.ts) e `VersionComparator` em [components.tsx](../../app/ui/components.tsx) passaram a exibir `baseVersion` da ficha usada e bloquear explicitamente aprovação quando `costStatus === 'unknown'` (`cost_status === 'unknown'` ou `policyBlockedReason`).
- **`US-20-04`**: [ApprovalHistoryPanel.tsx](../../app/web/src/ApprovalHistoryPanel.tsx) e [main.tsx](../../app/web/src/main.tsx) sincronizam `refreshToken` após envio/reconciliação em `ExecutionPanel` e exibem aviso explícito de limite de cancelamento pós-envio (*sem prometer desfazer efeito externo já enviado*).
- **`US-21-04`**: coberto por validação de download autorizado nativo em [test_browser_e2e.py](../../tests/test_browser_e2e.py) e testes de contrato em [api.test.ts](../../tests/ui/api.test.ts).

### 2. Contexto e concorrência (`US-39-01`, `US-39-02`, `US-39-03`)
- **`ContextSelector`** em [components.tsx](../../app/ui/components.tsx): renderiza placeholder explícito `"Selecione um contexto"` quando `active === null` sem escolher a primeira conta silenciosamente (`US-39-01`), mantém confirmação assíncrona sem atualização otimista (`US-39-02`) e adiciona diálogo de proteção de rascunho não salvo (`dirtyDraft` / `role="alertdialog"`) permitindo cancelar ou confirmar troca (`US-39-03`).

### 3. Indicadores e fontes (`US-40-01`, `US-40-02`)
- **`MetricCard`** em [components.tsx](../../app/ui/components.tsx) e `MetricValue` em [domain.ts](../../app/ui/domain.ts): suportam `quality` (`estimated`, `not_calculable`, `missing`), `missingInputs`, `definitionRevision`, guarda `comparisonAllowed` (exibe variação comparável quando compatível; omite variação com motivo explícito quando incompatível) e retorno de foco ao `<summary>` com `Escape`.

### 4. Tabelas e operação por teclado (`US-41-01..04`)
- **`DataTable`** em [components.tsx](../../app/ui/components.tsx) e `validateTableFilter` em [domain.ts](../../app/ui/domain.ts): valida `uniqueRowIds` bloqueando seleção diante de IDs duplicados (`US-41-01`), valida compatibilidade campo/operador associando erro `aria-describedby` ao filtro sem disparar `loadPage` (`US-41-02`), descarta respostas antigas fora de ordem (`US-41-03`), e limpa seleção ao trocar `contextId` exibindo escopo explícito `"selecionado(s) nesta consulta"` (`US-41-04`).

### 5. Evidências, downloads e timeline (`US-42-01..04`, `US-44-01..02`)
- **`EvidenceViewer`** em [components.tsx](../../app/ui/components.tsx): exibe `ID` e revisão exata, ação dedicada `"Baixar arquivo autorizado"` com bloqueio de `403` revogado sem expor arquivo, bloqueio de quarentena e restauração síncrona de foco ao botão acionador no fechamento por `Escape`.
- **`AuditTimelinePanel`** ([AuditTimelinePanel.tsx](../../app/web/src/AuditTimelinePanel.tsx)) + [audit.ts](../../app/ui/audit.ts): ordenação determinística (`sortAuditEvents` por `occurredAt` + desempate `id`), indicação do fuso ativo, deduplicação por `event_id` na paginação (`dedupeAuditEvents`) e recuperação de cursor expirado preservando seleção e filtros (`Recarregar mantendo seleção e filtros`).

## Pendências mantidas (status permanece `partial` / não `accepted`)
- Validação humana com leitor de tela real (NVDA/VoiceOver) em runtime implantado (`US-42-02/03/04`, `US-44-01/02`).
- Verificação end-to-end contra deploy de produção com provedor externo / SP-API / Ads reais e política financeira persistida (`US-20-02/04`, `US-21-04`, `US-39-*`, `US-40-*`, `US-41-*`).
