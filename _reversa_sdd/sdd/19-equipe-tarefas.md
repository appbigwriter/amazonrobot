# SPEC-19 — Equipe de agentes e gestão de tarefas

**Status:** PLANEJADO — especificação proposta, sem implementação ou integração validada.
**Versão:** 1.0 — 8 de dezembro de 2026.
**Fonte conceitual:** seções 7, 8, 22 e 33.
**Rota proposta:** `/equipe; /equipe/:agentId; /tarefas/:taskId`.
**Dependências de capacidade:** SPEC-01, SPEC-09, SPEC-06 e SPEC-26; SPEC-08 para pausa externa.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo e fronteira

**Componentes reutilizáveis:** SPEC-41, SPEC-44, SPEC-45 e SPEC-48. Consumir a pausa confirmada do servidor; ações em voo continuam visíveis e reconciliadas.

Dar visibilidade à responsabilidade, fila, permissões, dependências e consumo dos agentes. O gestor deve controlar trabalho sem confundir pausa com cancelamento ou reversão.

**Inclui:** Diretório da equipe, detalhe de agente, fila de tarefas, prioridade, permissões efetivas, consumo e pausa.

**Não inclui:** Permitir ao agente ampliar seu próprio acesso ou declarar revertida uma ação já consumada.

## 2. Elementos da página

| Elemento | Conteúdo e regra |
|---|---|
| E-19-01 — Diretório | Orquestrador e nove especialistas com papel, disponibilidade e módulo habilitado. |
| E-19-02 — Fila | Tarefa, objetivo, produto, estado, prioridade, responsável e dependência. |
| E-19-03 — Permissões | Acesso efetivo, limites, validade e referência à regra. |
| E-19-04 — Consumo | Uso de IA por tarefa quando mensurável e orçamento separado de Ads. |
| E-19-05 — Controles | Pausar futuras execuções, cancelar pendentes, repriorizar e solicitar revisão. |

## 3. Requisitos funcionais e permissões

- **RF-19-01:** Uma tarefa sempre tem responsável e critério de conclusão.
- **RF-19-02:** Pausa impede novas ações, mantendo reconciliação das já enviadas.
- **RF-19-03:** Cancelar tarefa não desfaz efeito externo.
- **RF-19-04:** Mudança de permissão exige competência administrativa adequada.

Leitura exige acesso à conta e ao objeto; alterações exigem competência específica reaplicada no servidor. Links profundos não contornam restrições. A interface informa o motivo de uma ação indisponível sem expor informações de outra conta.

## 4. Dados, contratos e estados

AgentProfile, AgentRun, Task, PermissionSnapshot, PauseScope e UsageRecord; agente disponível, em trabalho, pausado ou com falha, sem inferir disponibilidade do serviço externo.

**Contrato interno proposto:** ListarEquipe(contexto); ConsultarAgente(id); ListarTarefas(filters,cursor); AlterarPrioridade(taskId, expectedVersion, priority); SolicitarPausa(scope, reason); CancelarPendente(taskId).

Estes contratos descrevem a aplicação Team Amazon, sem afirmar endpoints externos disponíveis. Consultas carregam contexto autorizado; comandos carregam correlação e versão esperada. Conflito não sobrescreve alterações silenciosamente.

## 5. Estados de interface e requisitos não funcionais

- Carregamento tem indicação textual; estado vazio explica ausência e próxima ação. Erro parcial preserva blocos válidos e permite recuperação localizada.
- Dados atrasados exibem atualização; acesso negado não revela o conteúdo. Falha de rede não gera sucesso fictício nem repetição cega de comando.
- Filtros e contexto acompanham a navegação. Listas extensas usam paginação; troca de contexto descarta respostas de consultas antigas.
- Teclado, foco visível, rótulos, erros ligados aos campos e informação independente de cores são obrigatórios. Em telas estreitas, manter conteúdo e ações críticos acessíveis.
- Metas quantitativas de desempenho serão medidas no piloto; diferenciar espera local e processamento externo.

## 6. Stories e sprints

Estimativas relativas e provisórias. Sprints indicam sequência, sem calendário ou capacidade contratada. Dependências do mesmo sprint exigem execução sequencial. A disponibilidade dos domínios acima precede a story que os utiliza.

### US-19-01 — Mostrar papéis e trabalho atual

**Sprint:** S13
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 3
**Dependências:** Nenhuma story interna; observar dependências de capacidade.

Como gestor, quero consultar responsabilidade de cada agente, para entender quem faz o quê.

**Critérios de aceitação:**

1. Dado agente ativo, quando abro detalhe, então vejo missão, tarefa atual e próxima ação.
2. Dado especialista ainda não implantado, quando vejo diretório, então aparece planejado sem atividade fictícia.

**Tarefas:** Criar diretório e detalhe conectados ao runtime e módulos.

**Evidência de entrega:** Orquestrador, agente ativo e especialista futuro diferenciados.

### US-19-02 — Gerir fila e dependências

**Sprint:** S13
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-19-01; observar dependências de capacidade.

Como gestor, quero repriorizar trabalho autorizado, para direcionar esforço.

**Critérios de aceitação:**

1. Dada tarefa pendente, quando altero prioridade, então a fila respeita dependências e registra autor.
2. Dada tarefa em execução, quando tento cancelá-la como pendente, então recebo estado atual e alternativas.

**Tarefas:** Construir lista por cursor, prioridade versionada e cancelamento condicionado.

**Evidência de entrega:** Fila repriorizada sem violar dependências e rejeição de cancelamento indevido.

### US-19-03 — Consultar permissões e consumo

**Sprint:** S15
**Etapa:** F07
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-19-02; observar dependências de capacidade.

Como administrador, quero ver limites efetivos e uso, para controlar acesso e custo.

**Critérios de aceitação:**

1. Dada regra vigente, quando consulto agente, então escopo, teto e validade são visíveis.
2. Dado consumo não mensurável, quando consulto custo, então aparece indisponível e não gratuito.

**Tarefas:** Integrar snapshots e consumo atribuível; separar Ads e IA.

**Evidência de entrega:** Permissões efetivas comparadas a ações e consumo ausente identificado.

### US-19-04 — Pausar sem perder ações em andamento

**Sprint:** S15
**Etapa:** F07
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-19-03; observar dependências de capacidade.

Como gestor, quero interromper novas alterações, para revisar a operação com controle.

**Critérios de aceitação:**

1. Dada execução enviada, quando ativo pausa global, então novas alterações param e a enviada continua em reconciliação.
2. Dado usuário sem competência, quando solicita pausa ou retomada, então comando é recusado e auditado.

**Tarefas:** Integrar pausa, inventariar in-flight e proteger retomada.

**Evidência de entrega:** Demonstração de pausa com uma ação pendente e outra já enviada.

## 7. Validação e Definition of Done

Demonstrar os cenários das quatro stories, autorização no servidor, troca de contexto, estados indisponíveis e navegação por teclado. Registrar resultados por story e divergências. Não executar mudanças externas de demonstração sem autorização.

Concluir somente com critérios aceitos, contratos documentados, falhas demonstradas e eventos auditáveis. Módulos futuros permanecem indisponíveis até suas dependências; dados simulados precisam de identificação.

**Premissas a validar:** fontes acessíveis, papéis humanos, volumes e cobertura das integrações. Mudanças nessas premissas reabrem as stories afetadas antes de ampliar o escopo.

