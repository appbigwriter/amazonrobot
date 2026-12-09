# SPEC-48 — Elemento — Quadro de tarefas e dependências

**Status:** 🟡 PLANEJADO — especificação para implementação futura.  
**Versão:** 1.0 · **Data:** 8 de dezembro de 2026.  
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 8, 9, 19 e 22.  
**Dependências de capacidade:** SPEC-06 e SPEC-09.  
**Responsável de produto:** gestor da operação; responsável técnico a designar.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## Objetivo e resultado esperado

Apresentar trabalho, prioridade e impedimentos em quadro reutilizável, mantendo o motor de workflow como autoridade das transições. Arrastar cartão é uma solicitação de mudança, não uma autorização ou confirmação de conclusão.

## Escopo e limites

Colunas, cartões, filtros, dependências, ordenação e ações permitidas. Fora: planejamento autônomo do Orquestrador, execução externa e gestão completa da página de equipe.

Contratos internos propostos para implementação futura; nenhuma integração foi executada. Limites e parâmetros dependem de validação.

## Elementos e requisitos funcionais

| Elemento | Nome | Comportamento |
|---|---|---|
| E-48-01 | Cartão de tarefa | Identificador, objetivo, responsável, prioridade, estado, próxima ação e motivo de bloqueio com rótulos. |
| E-48-02 | Dependências | Lista de predecessoras e resultados necessários; visualização resumida navegável sem exigir grafo ilimitado. |
| E-48-03 | Ações e ordenação | Solicita transição, atribuição ou prioridade conforme capacidades; alternativa por menu acessível ao arraste. |

- **RF-48-01:** Estado confirmado só muda após resposta do motor; carregamento temporário não sinaliza sucesso.
- **RF-48-02:** Conclusão exige evidência de critério; arrastar não contorna verificação.
- **RF-48-03:** Dependência bloqueada permanece visível mesmo se sua tarefa estiver fora do filtro.
- **RF-48-04:** Prioridade não altera pré-condição nem competência do usuário.
- **RF-48-05:** Não criar dependência circular pelo elemento; servidor valida o grafo.

## Contratos, entidades e estados

Props: context, task_items, column_definition, filters, capabilities, revisions e selection. TaskCard contém task_id, revision, state, assignee, priority, blocked_reasons e dependencies_summary. QueryTaskBoard retorna páginas e totais com cobertura. RequestTransition(task_id, expected_revision, target_state, reason, evidence_ids) delega à SPEC-06. Eventos: selection_changed, transition_requested, transition_rejected e refresh_requested.

Comandos carregam contexto e revisão; o servidor revalida acesso e estado. Eventos identificam objeto, ator e correlação.

## Erros e requisitos não funcionais

INVALID_TRANSITION mantém posição confirmada e explica motivo. REVISION_CONFLICT recarrega cartão sem sobrescrever. DEPENDENCY_CYCLE recusa vínculo. ACCESS_DENIED bloqueia comando mesmo com botão visível. PAGE_INCOMPLETE informa cobertura.

Ordenação estável e paginação por colunas; não confundir total carregado com total da fila. Teclado permite selecionar e executar ações via menu; mudanças anunciam estado e mantêm foco. Cores de prioridade possuem texto. Visualização de dependências precisa de alternativa em lista.

## Stories e alocação de sprint

Pontos são preliminares. Ordenar dependências dentro da sprint; consumo em página não cria dependência inversa do elemento.

### US-48-01 — Renderizar quadro e cartões contextualizados

**Sprint:** S06
**Etapa:** F03
**Prioridade:** P0  
**Pontos:** 3  
**Dependências:** Nenhuma.

Como gestor, quero ver tarefas por estado para identificar trabalho pronto e bloqueado.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dadas tarefas da conta selecionada, quando abrir quadro, então mostra colunas, responsáveis e prioridades com próxima ação.
- **Dado/Quando/Então — falha ou limite:** Dado carregamento parcial, quando renderizar, então diferencia total conhecido de cartões carregados.

**Tarefas técnicas:** Definir TaskCard; mapear estados; implementar filtro e paginação.

**Evidência de entrega:** Quadro de referência com filas vazia, parcial, bloqueada e em verificação.

### US-48-02 — Inspecionar dependências e impedimentos

**Sprint:** S06
**Etapa:** F03
**Prioridade:** P0  
**Pontos:** 3  
**Dependências:** US-48-01.

Como operador, quero entender por que uma tarefa não avança para resolver a dependência correta.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dada predecessora pendente, quando abrir cartão, então mostra resultado necessário e referência permitida.
- **Dado/Quando/Então — falha ou limite:** Dada predecessora fora do filtro ou inacessível, quando inspecionar, então mantém razão do bloqueio sem revelar dado protegido.

**Tarefas técnicas:** Criar lista de dependências; indicar cobertura e acesso; evitar expansão ilimitada.

**Evidência de entrega:** Dependência navegável e motivo preservado com referência restrita.

### US-48-03 — Solicitar transição e reatribuição

**Sprint:** S12
**Etapa:** F06
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-48-02.

Como gestor autorizado, quero reorganizar trabalho respeitando o workflow.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dada transição permitida e revisão atual, quando confirmar pelo menu ou arraste, então servidor valida e atualiza estado.
- **Dado/Quando/Então — falha ou limite:** Dado ciclo, revisão antiga ou conclusão sem evidência, quando solicitar, então rejeita sem mover definitivamente o cartão.

**Tarefas técnicas:** Integrar comandos da SPEC-06; controlar pending; preservar seleção; tratar conflitos.

**Evidência de entrega:** Transição aceita e falhas de ciclo, concorrência e evidência insuficiente.

### US-48-04 — Qualificar teclado e atualização concorrente

**Sprint:** S14
**Etapa:** F07
**Prioridade:** P0  
**Pontos:** 3  
**Dependências:** US-48-03.

Como usuário de teclado, quero acompanhar atualizações sem perder contexto ou controle.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado menu de ações, quando usar teclado, então executa alternativa ao arraste e anuncia resultado confirmado.
- **Dado/Quando/Então — falha ou limite:** Dada atualização concorrente ou falha de rede, quando retornar, então preserva foco e recarrega estado sem ação duplicada.

**Tarefas técnicas:** Testar foco/anúncios; deduplicar comandos; atualizar cartão por revisão.

**Evidência de entrega:** Roteiro acessível com duas sessões e recuperação de falha.

## Validação e Definition of Done

- Demonstrar sucesso e falha de cada story com dados de teste identificados.
- Conferir isolamento, permissões e ausência de exposição indevida nos contratos afetados.
- Verificar requisitos funcionais e vincular evidências às stories.
- Documentar configuração, limites, erros e dependências ainda não habilitadas.
- Não substituir pendência externa por dado fictício ou declaração de sucesso.
- Aceitar cada incremento somente após seus critérios; stories de releases futuras permanecem planejadas.
