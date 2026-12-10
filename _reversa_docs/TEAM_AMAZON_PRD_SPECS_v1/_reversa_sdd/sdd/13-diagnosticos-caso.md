# SPEC-13 — Central de diagnóstico e detalhe do caso

**Status:** PLANEJADO — especificação proposta, sem implementação ou integração validada.
**Versão:** 1.0 — 8 de dezembro de 2026.
**Fonte conceitual:** seções 8, 10, 12 e 19.
**Rota proposta:** `/diagnosticos; /diagnosticos/:caseId`.
**Dependências de capacidade:** SPEC-01, SPEC-04, SPEC-06 e SPEC-09.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo e fronteira

**Componentes reutilizáveis:** SPEC-41, SPEC-42, SPEC-44 e SPEC-48. O workflow é a autoridade para transições; o quadro é sua representação interativa.

Abrir, investigar e encerrar problemas com clareza entre evidência, hipótese, recomendação e resolução. A interface deve revelar dependências e evitar conclusões baseadas apenas no envio de uma alteração.

**Inclui:** Lista, abertura, hipóteses, evidências, tarefas, propostas, dependências, conclusão e reabertura.

**Não inclui:** Encerrar problema sem critério verificável ou expor casos fora do acesso do usuário.

## 2. Elementos da página

| Elemento | Conteúdo e regra |
|---|---|
| E-13-01 — Fila | Estado, prioridade, produto, responsável, idade e próxima ação; filtros e cursor. |
| E-13-02 — Abertura | Descrição, origem, período, produtos e evidência inicial. |
| E-13-03 — Investigação | Hipóteses classificadas e verificações relacionadas. |
| E-13-04 — Plano | Tarefas, bloqueios e links para propostas e execuções. |
| E-13-05 — Resolução | Critério, evidência final, conclusão, limitações e reabertura. |

## 3. Requisitos funcionais e permissões

- **RF-13-01:** Conflito de edição exige comparação, sem sobrescrita silenciosa.
- **RF-13-02:** Sugerir casos semelhantes antes de duplicar, sem fundir contas distintas.
- **RF-13-03:** Recusar encerramento sem evidência do critério de resolução.
- **RF-13-04:** Hipótese não confirmada pode encerrar investigação justificada, sem declarar correção fictícia.

Leitura exige acesso à conta e ao objeto; alterações exigem competência específica reaplicada no servidor. Links profundos não contornam restrições. A interface informa o motivo de uma ação indisponível sem expor informações de outra conta.

## 4. Dados, contratos e estados

Case, Hypothesis, EvidenceReference, Task e Resolution; usar estados oficiais da SPEC-06, incluindo aguardando informação, bloqueado e falha.

**Contrato interno proposto:** ListarCasos(contexto, filters, cursor); CriarCaso(input, requestId); AtualizarCaso(id, expectedVersion, patch); SolicitarEncerramento(id, resolutionEvidence); ReabrirCaso(id, reason).

Estes contratos descrevem a aplicação Team Amazon, sem afirmar endpoints externos disponíveis. Consultas carregam contexto autorizado; comandos carregam correlação e versão esperada. Conflito não sobrescreve alterações silenciosamente.

## 5. Estados de interface e requisitos não funcionais

- Carregamento tem indicação textual; estado vazio explica ausência e próxima ação. Erro parcial preserva blocos válidos e permite recuperação localizada.
- Dados atrasados exibem atualização; acesso negado não revela o conteúdo. Falha de rede não gera sucesso fictício nem repetição cega de comando.
- Filtros e contexto acompanham a navegação. Listas extensas usam paginação; troca de contexto descarta respostas de consultas antigas.
- Teclado, foco visível, rótulos, erros ligados aos campos e informação independente de cores são obrigatórios. Em telas estreitas, manter conteúdo e ações críticos acessíveis.
- Metas quantitativas de desempenho serão medidas no piloto; diferenciar espera local e processamento externo.

## 6. Stories e sprints

Estimativas relativas e provisórias. Sprints indicam sequência, sem calendário ou capacidade contratada. Dependências do mesmo sprint exigem execução sequencial. A disponibilidade dos domínios acima precede a story que os utiliza.

### US-13-01 — Abrir e localizar casos

**Sprint:** S13
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 3
**Dependências:** Nenhuma story interna; observar dependências de capacidade.

Como operador, quero abrir caso com produtos e período, para organizar investigação.

**Critérios de aceitação:**

1. Dado formulário válido, quando envio duas vezes com mesma chave, então um único caso é criado.
2. Dado caso semelhante aberto, quando descrevo o problema, então recebo sugestão de vínculo.

**Tarefas:** Construir filtros, criação contextual e deduplicação assistida.

**Evidência de entrega:** Caso recuperado por filtro e repetição de comando sem duplicação.

### US-13-02 — Relacionar hipóteses e evidências

**Sprint:** S13
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-13-01; observar dependências de capacidade.

Como analista, quero documentar fundamentos, para explicitar o diagnóstico.

**Critérios de aceitação:**

1. Dada hipótese em investigação, quando anexo evidência, então origem e período ficam acessíveis sem confirmação automática.
2. Dado arquivo em quarentena, quando tento usá-lo como comprovação, então o uso fica bloqueado.

**Tarefas:** Criar painel de hipóteses, anexos autorizados e classificação justificada.

**Evidência de entrega:** Investigação com fato, hipótese e informação indisponível distinguíveis.

### US-13-03 — Acompanhar plano e bloqueios

**Sprint:** S14
**Etapa:** F07
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-13-02; observar dependências de capacidade.

Como gestor, quero ver responsáveis e dependências, para desbloquear o trabalho.

**Critérios de aceitação:**

1. Dada tarefa aguardando informação, quando abro plano, então vejo resposta faltante e responsável.
2. Dada transição inválida, quando arrasto cartão, então o domínio recusa e a UI restaura estado confirmado.

**Tarefas:** Representar dependências, aplicar transições condicionais e vincular propostas.

**Evidência de entrega:** Bloqueio resolvido e transição inválida sem estado visual falso.

### US-13-04 — Encerrar e reabrir com evidência

**Sprint:** S15
**Etapa:** F07
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-13-03; observar dependências de capacidade.

Como gestor, quero revisar conclusão e recorrência, para preservar aprendizado.

**Critérios de aceitação:**

1. Dada correção verificada, quando encerro, então critério atendido e evidência final ficam registrados.
2. Dada correção apenas enviada, quando encerro como resolvida, então aparece pendência de verificação.

**Tarefas:** Criar resolução, reabertura motivada e timeline imutável.

**Evidência de entrega:** Encerramento válido, tentativa recusada e reabertura auditados.

## 7. Validação e Definition of Done

Demonstrar os cenários das quatro stories, autorização no servidor, troca de contexto, estados indisponíveis e navegação por teclado. Registrar resultados por story e divergências. Não executar mudanças externas de demonstração sem autorização.

Concluir somente com critérios aceitos, contratos documentados, falhas demonstradas e eventos auditáveis. Módulos futuros permanecem indisponíveis até suas dependências; dados simulados precisam de identificação.

**Premissas a validar:** fontes acessíveis, papéis humanos, volumes e cobertura das integrações. Mudanças nessas premissas reabrem as stories afetadas antes de ampliar o escopo.

