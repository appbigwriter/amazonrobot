# SPEC-10 — Segurança, observabilidade e operação técnica

**Status:** 🟡 PLANEJADO — especificação para implementação futura.  
**Versão:** 1.0 · **Data:** 8 de dezembro de 2026.  
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 29, 31.5, 32 e 33.  
**Dependências de capacidade:** SPEC-01; infraestrutura inicial pode ser preparada em paralelo, sem liberar operação sem identidade.  
**Responsável de produto:** gestor da operação; responsável técnico a designar.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## Objetivo e resultado esperado

Dar condições de operação segura, investigação de falhas, controle de custos e recuperação. Distinguir falha do Team Amazon, indisponibilidade de fonte e problema comercial da conta.

## Escopo e limites

Decisão arquitetural, segredos, auditoria, telemetria, custo de IA, retenção, backup e qualificação de release. Fora: selecionar cloud por suposição, prometer SLA sem dimensionamento ou implantar produção com base nesta documentação.

Tecnologia, credenciais e limites numéricos não confirmados são premissas a validar. Os contratos abaixo são internos propostos, não endpoints oficiais da Amazon. Nenhuma conexão ou alteração externa foi realizada na elaboração desta spec.

## Elementos e requisitos funcionais

| Elemento | Nome | Comportamento |
|---|---|---|
| E-10-01 | Proteção e configuração | Referências de segredo, ambientes separados, logs saneados e acesso mínimo a arquivos e serviços. |
| E-10-02 | Telemetria e consumo | Correlação por caso/tarefa/execução, falhas, latência, tentativas e consumo; limites de IA independentes de Ads. |
| E-10-03 | Recuperação e release | Backup/restauração, retenção, resposta a incidentes, homologação e retorno sem reenviar ações externas. |

- **RF-10-01:** Credenciais não aparecem em prompts, exportações ou logs.
- **RF-10-02:** Auditoria registra alteração relevante sem dados pessoais desnecessários.
- **RF-10-03:** Retenção e descarte dependem de política aprovada e preservam referências necessárias.
- **RF-10-04:** Estimativa de custo é identificada e reconciliada quando houver apuração.
- **RF-10-05:** Loop sem progresso interrompe/escalona por limite configurado.
- **RF-10-06:** Retorno de release não reenvia ação externa nem apaga histórico.

## Contratos, entidades e estados

AuditEvent = {event_id, operation_id, actor, action, resource, revision?, correlation_id, occurred_at, outcome, reason_code}. UsageEvent guarda tarefa/agente, unidades, moeda, custo conhecido/estimado e período. HealthStatus separa aplicação, fila, armazenamento e conectores. Nenhum contrato carrega token aberto. Decisão arquitetural registra alternativas, custo estimado, limites de uso e responsável.

Comandos devem carregar correlação, contexto autorizado e versão quando houver alteração concorrente. Respostas separam resultado, avisos e impedimentos. Datas de observação, envio e confirmação são distintas; a UI não pode inferir sucesso externo a partir de um resultado local.

## Erros e requisitos não funcionais

SECRET_UNAVAILABLE bloqueia chamada dependente. TELEMETRY_FAILURE não permite ignorar controles críticos. COST_LIMIT_REACHED retém novas tarefas onerosas conforme regra. RESTORE_FAILED impede declarar prontidão.

Disponibilidade, latência, RPO/RTO e volume são SLOs propostos a aprovar após dimensionamento; não são resultados medidos. Homologação registra metas aprovadas, resultados e pendências. Stack e custos permanecem decisão F00/F01 com validação do gestor, sem contratação implícita.

F16/F17 qualificam a expansão e não adiam proteções essenciais do MVP. Antes de dados reais ou do gate G2, o incremento inicial deve ter isolamento e acesso negativo demonstrados, armazenamento de segredos e arquivos protegido, auditoria ativa e backup com restauração básica testada. As rotinas são preparadas em F01 e verificadas na integração de F04/F07; retenção e acesso a dados reais dependem da política aprovada. Se esse baseline falhar, o piloto real fica bloqueado, mesmo que o dashboard funcione.

## Stories e alocação de sprint

Pontos são estimativas relativas preliminares, sem equivalência com horas ou compromisso de prazo. Dependências de capacidade precisam estar disponíveis antes do aceite da story, exceto spikes independentes. Dentro da mesma sprint, ordenar dependências antes de consumidoras.

### US-10-01 — Decidir arquitetura e proteger ambientes

**Sprint:** S02
**Etapa:** F01
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** Nenhuma.

Como administrador técnico, quero registrar stack/custos e separar segredos para desenvolver sem expor credenciais.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dadas necessidades e evidências do spike, quando decidir arquitetura, então registra alternativas, stack proposta, custos e pendências; ambientes usam referências de segredo.
- **Dado/Quando/Então — falha ou limite:** Dado segredo em mensagem de erro, quando registrar, então saneia e impede exposição em exportação; decisão sem evidência mantém premissa pendente.
- **Dado/Quando/Então — preservação inicial:** Dado banco e arquivos de teste em homologação, quando executar backup e restauração isolada, então recupera registros e vínculos sem reenviar ações externas; falha mantém o gate de dados reais bloqueado.
- **Dado/Quando/Então — auditoria inicial:** Dada alteração de papel, contexto ou importação desde F01/F02, quando persistir, então gera AuditEvent básico com ator, objeto, instante e resultado, sem esperar a correlação avançada de F04.

**Tarefas técnicas:** Produzir decisão arquitetural; configurar ambientes; referências seguras; redaction; identidades técnicas; baseline de backup/restauração e armazenamento protegido; AuditEvent básico obrigatório desde as primeiras mutações. Reestimar a story antes de execução e fatiar se o escopo exceder capacidade.

**Evidência de entrega:** Registro de decisão e checklist de ambientes/logs sem credenciais, custos explicitamente estimados.

### US-10-02 — Instrumentar auditoria e limites de IA

**Sprint:** S06
**Etapa:** F04
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-10-01.

Como gestor, quero atribuir falhas e consumo às tarefas para controlar custos e investigar ocorrências.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dada tarefa com IA e conector, quando consultar trilha, então correlaciona ações, custo estimado/apurado e respostas saneadas.
- **Dado/Quando/Então — falha ou limite:** Dado limite de IA ou loop sem progresso, quando tentar chamada, então retém/escalona sem usar orçamento de Ads como substituto.
- **Dado/Quando/Então — gate MVP:** Dado fluxo integrado para dados reais, quando qualificar o baseline até G2/F07, então isolamento, acesso negativo, segredos, auditoria e restauração básica devem ter evidência aceita; ausência bloqueia o piloto, sem aguardar F16/F17 para iniciar a proteção.

**Tarefas técnicas:** Emitir eventos estruturados; ledger de uso; limites; detecção de loop; classificar falhas internas/externas.

**Evidência de entrega:** Trilha correlacionada e bloqueio por limite de consumo configurado.

### US-10-03 — Qualificar isolamento e resposta a incidentes

**Sprint:** S22
**Etapa:** F16
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-10-01, US-10-02.

Como responsável técnico, quero revisar proteção e resposta a incidentes antes de ampliar o uso.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dadas políticas aprovadas, quando qualificar, então testa isolamento, descarte autorizado e preservação da auditoria.
- **Dado/Quando/Então — falha ou limite:** Dada tentativa de acesso cruzado ou instrução externa de exfiltração, quando avaliar, então bloqueia e registra sem executar.

**Tarefas técnicas:** Revisar ameaças; testar arquivos/agentes; definir runbook de incidente; registrar exceções e responsáveis.

**Evidência de entrega:** Relatório de qualificação com falhas corrigidas ou bloqueios de release.

### US-10-04 — Ensaiar restauração e liberar piloto

**Sprint:** S22
**Etapa:** F17
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-10-03.

Como gestor, quero evidência de recuperação para decidir entrada ou expansão do piloto.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado backup de homologação, quando restaurar isoladamente, então confere consistência e acesso aos dossiês e histórico.
- **Dado/Quando/Então — falha ou limite:** Dado restore inconsistente ou ação externa desconhecida, quando avaliar release, então bloqueia liberação e exige reconciliação.

**Tarefas técnicas:** Planejar ensaio de restauração; medir RPO/RTO contra SLO aprovado; revisar retorno de versão e checklist de aceite.

**Evidência de entrega:** Relatório futuro de ensaio, critérios e decisão formal; a elaboração da spec não executa o teste.

## Validação e Definition of Done

- Demonstrar sucesso e falha de cada story com dados de teste identificados.
- Conferir isolamento, permissões e ausência de exposição indevida nos contratos afetados.
- Verificar requisitos funcionais e vincular evidências às stories.
- Documentar configuração, limites, erros e dependências ainda não habilitadas.
- Não substituir pendência externa por dado fictício ou declaração de sucesso.
- Aceitar cada incremento somente após seus critérios; stories de releases futuras permanecem planejadas.
