# SPEC-20 — Central de aprovações

**Status:** PLANEJADO — especificação proposta, sem implementação ou integração validada.
**Versão:** 1.0 — 8 de dezembro de 2026.
**Fonte conceitual:** seções 23 e 24.
**Rota proposta:** `/aprovacoes; /aprovacoes/:proposalId`.
**Dependências de capacidade:** SPEC-01, SPEC-09, SPEC-07 e SPEC-08.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo e fronteira

**Componentes reutilizáveis:** SPEC-42, SPEC-43, SPEC-44 e SPEC-46. O comparador emite intenção sobre revisão exata; autorização e despacho continuam separados da UI.

Permitir decisão sobre uma proposta concreta, versionada e acompanhada de impacto, evidências e plano de verificação. A tela deve evitar que aprovar seja confundido com executar ou com confirmar resultado.

**Inclui:** Fila de propostas, revisão de antes/depois, custos, pendências, aprovação, ajustes, rejeição e acompanhamento.

**Não inclui:** Autorizar genericamente qualquer ação futura ou presumir que aprovação garante aplicação externa.

## 2. Elementos da página

| Elemento | Conteúdo e regra |
|---|---|
| E-20-01 — Fila | Tipo, produto/campanha, prioridade, solicitante, custo, validade e estado. |
| E-20-02 — Comparador | Campos atuais e propostos, alcance e versão do estado usado. |
| E-20-03 — Fundamentos | Evidências, justificativa, faltantes, riscos concretos e dependências. |
| E-20-04 — Decisão | Aprovar, solicitar ajustes e rejeitar com motivo; mostrar competência do aprovador. |
| E-20-05 — Pós-decisão | Autorização aplicada, execução, verificação e limites de reversão. |

## 3. Requisitos funcionais e permissões

- **RF-20-01:** Aprovação vincula versão e escopo exatos.
- **RF-20-02:** Mudança material exige revisão ou regra persistente explicitamente aplicável.
- **RF-20-03:** Servidor confere competência e estado antes de registrar a decisão.
- **RF-20-04:** Revogação antes do envio impede nova execução; ação enviada exige tratamento próprio.

Leitura exige acesso à conta e ao objeto; alterações exigem competência específica reaplicada no servidor. Links profundos não contornam restrições. A interface informa o motivo de uma ação indisponível sem expor informações de outra conta.

## 4. Dados, contratos e estados

ProposalVersion, FieldDiff, ApprovalDecision, ApplicablePolicy, Execution e Verification; pendente, aprovada, ajustes solicitados, rejeitada, vencida e substituída.

**Contrato interno proposto:** ListarPropostas(contexto,filters,cursor); ConsultarRevisao(id,version); DecidirProposta(id,version,decision,reason,requestId); RevogarAntesDoEnvio(approvalId). Resposta inclui estado confirmado e eventId.

Estes contratos descrevem a aplicação Team Amazon, sem afirmar endpoints externos disponíveis. Consultas carregam contexto autorizado; comandos carregam correlação e versão esperada. Conflito não sobrescreve alterações silenciosamente.

## 5. Estados de interface e requisitos não funcionais

- Carregamento tem indicação textual; estado vazio explica ausência e próxima ação. Erro parcial preserva blocos válidos e permite recuperação localizada.
- Dados atrasados exibem atualização; acesso negado não revela o conteúdo. Falha de rede não gera sucesso fictício nem repetição cega de comando.
- Filtros e contexto acompanham a navegação. Listas extensas usam paginação; troca de contexto descarta respostas de consultas antigas.
- Teclado, foco visível, rótulos, erros ligados aos campos e informação independente de cores são obrigatórios. Em telas estreitas, manter conteúdo e ações críticos acessíveis.
- Metas quantitativas de desempenho serão medidas no piloto; diferenciar espera local e processamento externo.

## 6. Stories e sprints

Estimativas relativas e provisórias. Sprints indicam sequência, sem calendário ou capacidade contratada. Dependências do mesmo sprint exigem execução sequencial. A disponibilidade dos domínios acima precede a story que os utiliza.

### US-20-01 — Organizar fila de decisões

**Sprint:** S11
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 3
**Dependências:** Nenhuma story interna; observar dependências de capacidade.

Como aprovador, quero localizar propostas sob minha competência, para decidir com foco.

**Critérios de aceitação:**

1. Dada proposta autorizada para meu papel, quando filtro fila, então vejo tipo, escopo, custo e validade.
2. Dada proposta de outra conta, quando acesso link direto, então não recebo conteúdo protegido.

**Tarefas:** Construir fila paginada, filtros e controle de acesso por objeto.

**Evidência de entrega:** Fila por competência e tentativa indevida de link verificadas.

### US-20-02 — Revisar antes e depois

**Sprint:** S12
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-20-01; observar dependências de capacidade.

Como aprovador, quero comparar mudança e evidências, para aprovar resultado concreto.

**Critérios de aceitação:**

1. Dada alteração de listing, quando reviso, então vejo diferenças por campo e versão da ficha usada.
2. Dado custo desconhecido relevante, quando reviso campanha, então a lacuna impede aprovação segundo política.

**Tarefas:** Criar comparadores por tipo e renderizar faltantes, custos e plano de verificação.

**Evidência de entrega:** Propostas de listing e campanha com comparações e bloqueio explícitos.

### US-20-03 — Registrar decisão versionada

**Sprint:** S14
**Etapa:** F07
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-20-02; observar dependências de capacidade.

Como aprovador, quero aprovar, rejeitar ou pedir ajustes, para controlar o que será executado.

**Critérios de aceitação:**

1. Dada versão vigente, quando aprovo, então decisão referencia seu conteúdo exato e o aprovador.
2. Dada atualização concorrente, quando decido versão antiga, então decisão é recusada e nova revisão é exigida.

**Tarefas:** Comando idempotente, motivo por decisão e tratamento de versão vencida.

**Evidência de entrega:** Decisão repetida sem duplicação e conflito de versão reproduzido.

### US-20-04 — Acompanhar decisão e revogação

**Sprint:** S14
**Etapa:** F07
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-20-03; observar dependências de capacidade.

Como gestor, quero ver o que ocorreu após aprovar, para manter controle da execução.

**Critérios de aceitação:**

1. Dada aprovação ainda não enviada, quando revogo, então novas execuções ficam impedidas.
2. Dada ação já enviada, quando tento revogar, então vejo estado real e limite de cancelamento sem promessa de desfazer.

**Tarefas:** Relacionar decisão, execução e conferência; implementar revogação condicionada.

**Evidência de entrega:** Trilha completa com revogação pré-envio e ação em processamento.

## 7. Validação e Definition of Done

Demonstrar os cenários das quatro stories, autorização no servidor, troca de contexto, estados indisponíveis e navegação por teclado. Registrar resultados por story e divergências. Não executar mudanças externas de demonstração sem autorização.

Concluir somente com critérios aceitos, contratos documentados, falhas demonstradas e eventos auditáveis. Módulos futuros permanecem indisponíveis até suas dependências; dados simulados precisam de identificação.

**Premissas a validar:** fontes acessíveis, papéis humanos, volumes e cobertura das integrações. Mudanças nessas premissas reabrem as stories afetadas antes de ampliar o escopo.

