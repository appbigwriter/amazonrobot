# SPEC-06 — Casos, tarefas e motor de workflow

**Status:** 🟡 PLANEJADO — especificação para implementação futura.  
**Versão:** 1.0 · **Data:** 8 de dezembro de 2026.  
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 8, 9, 10, 12 e 19.  
**Dependências de capacidade:** SPEC-01, SPEC-02 e SPEC-04.  
**Responsável de produto:** gestor da operação; responsável técnico a designar.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## Objetivo e resultado esperado

Converter problemas e solicitações em trabalho rastreável com responsável, dependências e critérios verificáveis. Impedir encerramento prematuro e preservar diferenças entre caso, tarefa, proposta e execução.

## Escopo e limites

Casos, hipóteses, tarefas, prioridade, transições, dependências e recorrência. Fora: executar alterações externas ou definir a verdade de uma hipótese sem evidência.

Tecnologia, credenciais e limites numéricos não confirmados são premissas a validar. Os contratos abaixo são internos propostos, não endpoints oficiais da Amazon. Nenhuma conexão ou alteração externa foi realizada na elaboração desta spec.

## Elementos e requisitos funcionais

| Elemento | Nome | Comportamento |
|---|---|---|
| E-06-01 | Caso e hipóteses | Problema, contexto, objetos, evidências, explicações alternativas e critério de resolução. |
| E-06-02 | Fila e dependências | Tarefa com responsável, prioridade, resultado esperado e bloqueios com próxima ação. |
| E-06-03 | Máquina de estados | Detectado, investigação, ação preparada, aprovação quando necessária, execução, verificação e conclusão; também espera, bloqueio, falha e cancelamento. |

- **RF-06-01:** Tarefa possui um responsável e critério de conclusão.
- **RF-06-02:** Prioridade considera impacto, urgência, confiança, custo, esforço e dependências com pesos configuráveis.
- **RF-06-03:** Grafo não aceita ciclo.
- **RF-06-04:** Bloqueado não é concluído; cancelamento não desfaz ação enviada.
- **RF-06-05:** Recorrência se vincula ao histórico e pedido repetido não gera ação duplicada.
- **RF-06-06:** Caso só encerra quando o critério foi conferido ou a hipótese foi descartada com justificativa.

## Contratos, entidades e estados

CreateCase recebe context, issue, objects, period e evidence_ids. TransitionTask recebe task_id, expected_revision, target_state, reason e completion_evidence_ids. Dependency = {predecessor_task_id, required_outcome}. Eventos CaseCreated, TaskBlocked, ProposalRequired e VerificationRequired carregam correlation_id. Caso pode ter várias tarefas e propostas; seu encerramento é independente de mero término de uma tarefa.

Comandos devem carregar correlação, contexto autorizado e versão quando houver alteração concorrente. Respostas separam resultado, avisos e impedimentos. Datas de observação, envio e confirmação são distintas; a UI não pode inferir sucesso externo a partir de um resultado local.

## Erros e requisitos não funcionais

INVALID_TRANSITION mostra estado e alternativas válidas. DEPENDENCY_CYCLE recusa vínculo. MISSING_COMPLETION_EVIDENCE impede conclusão. CONCURRENT_UPDATE exige nova leitura. RESPONSIBLE_UNAVAILABLE pede reatribuição.

Transição e evento devem persistir consistentemente. Entrega repetida de eventos não duplica tarefas. Linha do tempo deve ordenar por identificação/correlação mesmo com datas coincidentes. Peso de prioridade não deve esconder ocorrência crítica.

## Stories e alocação de sprint

Pontos são estimativas relativas preliminares, sem equivalência com horas ou compromisso de prazo. Dependências de capacidade precisam estar disponíveis antes do aceite da story, exceto spikes independentes. Dentro da mesma sprint, ordenar dependências antes de consumidoras.

### US-06-01 — Abrir caso com hipótese e escopo

**Sprint:** S05
**Etapa:** F03
**Prioridade:** P0  
**Pontos:** 3  
**Dependências:** Nenhuma.

Como gestor, quero registrar problema, produtos, período e evidências para iniciar investigação contextualizada.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dada percepção de baixa visitação, quando abrir caso, então registra relato e não marca hipótese como confirmada.
- **Dado/Quando/Então — falha ou limite:** Dado caso sem contexto obrigatório, quando salvar, então aponta o campo faltante sem iniciar tarefas em conta indefinida.

**Tarefas técnicas:** Criar contrato; vincular objetos/evidências; classificar conclusões e lacunas.

**Evidência de entrega:** Caso com duas hipóteses e fontes rastreáveis.

### US-06-02 — Distribuir tarefas e dependências

**Sprint:** S05
**Etapa:** F03
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-06-01.

Como Orquestrador, quero atribuir tarefas e dependências para coordenar especialistas.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dadas análise financeira e proposta de Ads dependente, quando relacionar, então a proposta aguarda o resultado requerido.
- **Dado/Quando/Então — falha ou limite:** Dado vínculo que forma ciclo, quando persistir, então recusa e identifica a cadeia circular.

**Tarefas técnicas:** Criar DAG; validar responsável/critério; calcular prontidão; registrar bloqueio e próxima ação.

**Evidência de entrega:** Fila com tarefa pronta, bloqueada e teste de ciclo.

### US-06-03 — Exigir transições e verificação

**Sprint:** S05
**Etapa:** F03
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-06-01, US-06-02.

Como gestor, quero estados confiáveis para saber se uma correção foi proposta ou verificada.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dada execução enviada, quando atualizar caso, então entra em verificação e só conclui com evidência.
- **Dado/Quando/Então — falha ou limite:** Dado agente tentando concluir por mero envio, quando validar transição, então bloqueia e pede verificação.

**Tarefas técnicas:** Implementar transições; registrar ator/motivo; integrar eventos de proposta e execução.

**Evidência de entrega:** Linha do tempo completa e conclusão prematura bloqueada.

### US-06-04 — Priorizar e tratar recorrência

**Sprint:** S05
**Etapa:** F03
**Prioridade:** P0  
**Pontos:** 3  
**Dependências:** US-06-02, US-06-03.

Como gestor, quero reorganizar fila e relacionar recorrências para concentrar esforço útil.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado impedimento crítico recorrente, quando detectar, então vincula histórico e reprioriza com justificativa.
- **Dado/Quando/Então — falha ou limite:** Dado pedido repetido ainda aberto, quando receber, então oferece caso existente sem duplicar execução.

**Tarefas técnicas:** Definir chave de correlação; implementar reabertura; auditar prioridade e cancelamento.

**Evidência de entrega:** Recorrência vinculada e pedido duplicado consolidado.

## Validação e Definition of Done

- Demonstrar sucesso e falha de cada story com dados de teste identificados.
- Conferir isolamento, permissões e ausência de exposição indevida nos contratos afetados.
- Verificar requisitos funcionais e vincular evidências às stories.
- Documentar configuração, limites, erros e dependências ainda não habilitadas.
- Não substituir pendência externa por dado fictício ou declaração de sucesso.
- Aceitar cada incremento somente após seus critérios; stories de releases futuras permanecem planejadas.
