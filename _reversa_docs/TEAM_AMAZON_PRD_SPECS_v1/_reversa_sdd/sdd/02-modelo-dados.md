# SPEC-02 — Modelo de domínio e persistência

**Status:** 🟡 PLANEJADO — especificação para implementação futura.  
**Versão:** 1.0 · **Data:** 8 de dezembro de 2026.  
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 5, 15, 20 e 28.  
**Dependências de capacidade:** SPEC-01.  
**Responsável de produto:** gestor da operação; responsável técnico a designar.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## Objetivo e resultado esperado

Preservar diferenças entre produto, item de catálogo, oferta e versão de conteúdo, sustentando o ciclo de decisão. O ASIN não é chave universal da ficha comercial interna; a modelagem deve permitir múltiplas contas sem confundir seus dados.

## Escopo e limites

Entidades, relações, identificadores internos, revisões e integridade. Fora: selecionar banco/ORM, implementar relatórios completos ou migrar legado ainda não identificado.

Tecnologia, credenciais e limites numéricos não confirmados são premissas a validar. Os contratos abaixo são internos propostos, não endpoints oficiais da Amazon. Nenhuma conexão ou alteração externa foi realizada na elaboração desta spec.

## Elementos e requisitos funcionais

| Elemento | Nome | Comportamento |
|---|---|---|
| E-02-01 | Identidade comercial | Product guarda ficha validada; CatalogItem guarda ASIN por marketplace; Offer guarda SKU e condições por conta/marketplace. |
| E-02-02 | Trabalho e decisão | Case, Task, Hypothesis, Proposal, Approval, Execution e Verification possuem relações e autores próprios. |
| E-02-03 | Snapshots de estado | ObservedSnapshot, DesiredRevision, SubmittedPayload e ConfirmedSnapshot preservam versões, fontes e datas. |

- **RF-02-01:** SKU é único dentro da conta/marketplace; ASIN não identifica toda a oferta.
- **RF-02-02:** Um produto pode ter várias ofertas; arquivamento não apaga trilha de execução.
- **RF-02-03:** Aprovação referencia proposta e revisão imutáveis.
- **RF-02-04:** Associação incorreta é corrigida com histórico, sem fusão automática por semelhança.
- **RF-02-05:** Estados observado, desejado, enviado e confirmado não se sobrescrevem.

## Contratos, entidades e estados

Envelope interno: {id, operation_id, account_id?, marketplace_id?, revision, created_at, updated_at, provenance_id?}. Comandos recebem expected_revision; leituras retornam revision e observed_at. Eventos usam event_id e correlation_id. Relações exigem escopo compatível. Custos registram vigência e moeda; métricas registram definição e período.

Comandos devem carregar correlação, contexto autorizado e versão quando houver alteração concorrente. Respostas separam resultado, avisos e impedimentos. Datas de observação, envio e confirmação são distintas; a UI não pode inferir sucesso externo a partir de um resultado local.

## Erros e requisitos não funcionais

REVISION_CONFLICT exige recarregar e comparar. SCOPE_MISMATCH recusa vínculo entre operações. DUPLICATE_OFFER aponta registro existente. REFERENCE_IN_USE impede remoção destrutiva.

Integridade referencial deve existir no armazenamento e aplicação. Datas usam referência temporal inequívoca; números monetários preservam precisão decimal. Migrações devem ter plano de retorno que preserve eventos e registros já produzidos.

## Stories e alocação de sprint

Pontos são estimativas relativas preliminares, sem equivalência com horas ou compromisso de prazo. Dependências de capacidade precisam estar disponíveis antes do aceite da story, exceto spikes independentes. Dentro da mesma sprint, ordenar dependências antes de consumidoras.

### US-02-01 — Separar produto, catálogo e oferta

**Sprint:** S01
**Etapa:** F01
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** Nenhuma.

Como responsável por catálogo, quero vincular produto, ASIN e SKU para gerir conteúdo e condições comerciais corretamente.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado produto com duas ofertas permitidas, quando consultar dossiê, então distingue SKU, ASIN e contexto de cada oferta.
- **Dado/Quando/Então — falha ou limite:** Dado SKU duplicado na mesma conta/marketplace, quando cadastrar, então rejeita ou exige associação explícita ao existente.

**Tarefas técnicas:** Definir esquema e chaves; criar relações; validar unicidade contextual.

**Evidência de entrega:** Diagrama lógico e registros demonstrando cardinalidades e rejeição de duplicação.

### US-02-02 — Relacionar investigação e decisão

**Sprint:** S01
**Etapa:** F01
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-02-01.

Como Orquestrador, quero relacionar caso, proposta e execução para rastrear o motivo da mudança.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado caso com duas propostas, quando aprovar uma, então execução referencia somente a revisão aprovada.
- **Dado/Quando/Então — falha ou limite:** Dada aprovação de revisão antiga, quando vinculá-la à nova versão, então recusa a associação.

**Tarefas técnicas:** Criar entidades de trabalho; estabelecer IDs estáveis; consultar cadeia causal.

**Evidência de entrega:** Consulta percorrendo caso, evidência, proposta, aprovação, execução e verificação.

### US-02-03 — Versionar os quatro estados

**Sprint:** S01
**Etapa:** F01
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-02-01, US-02-02.

Como aprovador, quero distinguir observado, desejado, enviado e confirmado para saber o que aconteceu.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dada proposta não enviada, quando abrir produto, então observado permanece intacto e desejado aparece como proposta.
- **Dado/Quando/Então — falha ou limite:** Dadas edições concorrentes da mesma revisão, quando salvar a segunda, então retorna conflito sem sobrescrever.

**Tarefas técnicas:** Criar snapshots imutáveis; aplicar controle otimista; preservar hash/proveniência.

**Evidência de entrega:** Demonstração dos quatro estados e de conflito de revisão.

### US-02-04 — Preservar integridade e arquivamento

**Sprint:** S01
**Etapa:** F01
**Prioridade:** P0  
**Pontos:** 3  
**Dependências:** US-02-02, US-02-03.

Como administrador, quero arquivar objetos preservando referências para manter a operação auditável.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado produto com execuções, quando arquivar, então sai das filas ativas e mantém histórico autorizado.
- **Dado/Quando/Então — falha ou limite:** Dada evidência de outra operação, quando tentar vinculá-la, então rejeita por escopo sem expor conteúdo.

**Tarefas técnicas:** Definir arquivamento e referências; preparar migrações; testar integridade e isolamento.

**Evidência de entrega:** Relatório estrutural e consulta histórica após arquivamento.

## Validação e Definition of Done

- Demonstrar sucesso e falha de cada story com dados de teste identificados.
- Conferir isolamento, permissões e ausência de exposição indevida nos contratos afetados.
- Verificar requisitos funcionais e vincular evidências às stories.
- Documentar configuração, limites, erros e dependências ainda não habilitadas.
- Não substituir pendência externa por dado fictício ou declaração de sucesso.
- Aceitar cada incremento somente após seus critérios; stories de releases futuras permanecem planejadas.
