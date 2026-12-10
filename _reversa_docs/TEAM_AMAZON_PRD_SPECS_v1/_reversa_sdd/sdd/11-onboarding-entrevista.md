# SPEC-11 — Onboarding e entrevista adaptativa

**Status:** PLANEJADO — especificação proposta, sem implementação ou integração validada.
**Versão:** 1.0 — 8 de dezembro de 2026.
**Fonte conceitual:** seções 6, 11 e 15.
**Rota proposta:** `/onboarding`.
**Dependências de capacidade:** SPEC-01, SPEC-02, SPEC-03, SPEC-04, SPEC-09; SPEC-25 para entrevista adaptativa em F05.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo e fronteira

**Componentes reutilizáveis:** SPEC-39, SPEC-41, SPEC-42 e SPEC-47. Consumir os incrementos disponíveis conforme as stories; a entrevista não depende de capacidades futuras de anexos/listing.

Construir um dossiê suficiente para iniciar diagnóstico sem exigir que o gestor interprete todos os relatórios. Salvar progresso, distinguir dado fornecido de observado e explicar lacunas que impedem decisões.

**Inclui:** Operação, objetivos, responsáveis, produtos prioritários, fontes, capacidades, permissões propostas e entrevista baseada nas informações conhecidas.

**Não inclui:** Adesão automática a programas, solicitação de senha e promessa de diagnóstico com fontes inexistentes.

## 2. Elementos da página

| Elemento | Conteúdo e regra |
|---|---|
| E-11-01 — Identidade | Conta, marketplace, marca, responsável e objetivos com origem e data. |
| E-11-02 — Fontes | Modo conectado, leitura, importação ou assistido, com capacidade efetivamente validada. |
| E-11-03 — Produtos | Seleção paginada por produto/ASIN/SKU e motivo de prioridade. |
| E-11-04 — Entrevista | Pergunta, finalidade, resposta, documento e opção ainda não sei. |
| E-11-05 — Revisão | Dossiê, pendências, premissas e plano inicial. |

## 3. Requisitos funcionais e permissões

- **RF-11-01:** Consultar fatos atuais antes de repetir perguntas; revalidar contradições.
- **RF-11-02:** Ainda não sei constitui lacuna explícita, nunca zero.
- **RF-11-03:** Permissões propostas não ativam execução; encaminhar à SPEC-07.
- **RF-11-04:** Concluir onboarding não confirma saúde da conta.

Leitura exige acesso à conta e ao objeto; alterações exigem competência específica reaplicada no servidor. Links profundos não contornam restrições. A interface informa o motivo de uma ação indisponível sem expor informações de outra conta.

## 4. Dados, contratos e estados

OnboardingSession, OperationProfile, Answer, EvidenceReference e ProductSelection; estados rascunho, aguardando informação, pronto para diagnóstico e concluído.

**Contrato interno proposto:** ConsultarOnboarding(contexto); SalvarResposta(sessionId, fieldId, value, source, expectedVersion); GerarProximasPerguntas(sessionId); PrepararDiagnostico(sessionId). Retorno inclui version, missingFields e blockingReasons.

Estes contratos descrevem a aplicação Team Amazon, sem afirmar endpoints externos disponíveis. Consultas carregam contexto autorizado; comandos carregam correlação e versão esperada. Conflito não sobrescreve alterações silenciosamente.

## 5. Estados de interface e requisitos não funcionais

- Carregamento tem indicação textual; estado vazio explica ausência e próxima ação. Erro parcial preserva blocos válidos e permite recuperação localizada.
- Dados atrasados exibem atualização; acesso negado não revela o conteúdo. Falha de rede não gera sucesso fictício nem repetição cega de comando.
- Filtros e contexto acompanham a navegação. Listas extensas usam paginação; troca de contexto descarta respostas de consultas antigas.
- Teclado, foco visível, rótulos, erros ligados aos campos e informação independente de cores são obrigatórios. Em telas estreitas, manter conteúdo e ações críticos acessíveis.
- Metas quantitativas de desempenho serão medidas no piloto; diferenciar espera local e processamento externo.

## 6. Stories e sprints

Estimativas relativas e provisórias. Sprints indicam sequência, sem calendário ou capacidade contratada. Dependências do mesmo sprint exigem execução sequencial. A disponibilidade dos domínios acima precede a story que os utiliza.

### US-11-01 — Salvar operação e progresso

**Sprint:** S04
**Etapa:** F02
**Prioridade:** P0
**Pontos:** 3
**Dependências:** Nenhuma story interna; observar dependências de capacidade.

Como gestor, quero registrar informações em etapas, para retomar sem repetir respostas.

**Critérios de aceitação:**

1. Dado um rascunho salvo, quando retorno à sessão, então os campos válidos e a etapa são restaurados.
2. Dado marketplace obrigatório ausente, quando avanço, então o campo recebe erro e os demais dados permanecem salvos.

**Tarefas:** Implementar persistência por versão, origem de campos e resumo de progresso.

**Evidência de entrega:** Retomada demonstrada após fechar sessão e duas versões de resposta auditadas.

### US-11-02 — Mapear fontes e produtos iniciais

**Sprint:** S04
**Etapa:** F02
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-11-01; observar dependências de capacidade.

Como operador, quero vincular relatórios e produtos, para dar escopo ao diagnóstico.

**Critérios de aceitação:**

1. Dado relatório aceito, quando seleciono produtos, então preservo ASIN/SKU e contexto de origem.
2. Dado arquivo de outra conta, quando tento vinculá-lo, então a mistura é recusada com explicação.

**Tarefas:** Integrar capacidades, seleção paginada e associação de importações sem duplicação.

**Evidência de entrega:** Fonte no modo validado para o piloto demonstrada, com rejeição por contexto incompatível. Demonstrar conexão e importação quando ambos fizerem parte do escopo; um MVP por importação/assistência não exige conexão externa fictícia.

### US-11-03 — Conduzir entrevista adaptativa

**Sprint:** S08
**Etapa:** F05
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-11-02; observar dependências de capacidade.

Como gestor, quero responder apenas lacunas relevantes, para reduzir esforço e esclarecer decisões.

**Critérios de aceitação:**

1. Dado prazo já validado, quando perguntas são calculadas, então a pergunta redundante é omitida.
2. Dadas respostas contraditórias, quando avanço, então recebo pedido de resolução sem escolha silenciosa.

**Tarefas:** Integrar SPEC-25, ordenar bloqueios e justificar cada pergunta.

**Evidência de entrega:** Sessão com informação conhecida, contradição e resposta desconhecida registradas.

### US-11-04 — Revisar e iniciar diagnóstico

**Sprint:** S09
**Etapa:** F05
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-11-03; observar dependências de capacidade.

Como gestor, quero revisar dossiê e limitações, para iniciar investigação com escopo claro.

**Critérios de aceitação:**

1. Dado dossiê suficiente, quando confirmo o escopo, então tarefas vinculadas são criadas sem alterações externas.
2. Dado acesso essencial ausente, quando inicio, então vejo limitação e alternativa assistida.

**Tarefas:** Criar revisão final, comando idempotente e distinção de bloqueios independentes.

**Evidência de entrega:** Plano criado uma vez com responsável, produtos e critério de conclusão.

## 7. Validação e Definition of Done

Demonstrar os cenários das quatro stories, autorização no servidor, troca de contexto, estados indisponíveis e navegação por teclado. Registrar resultados por story e divergências. Não executar mudanças externas de demonstração sem autorização.

Concluir somente com critérios aceitos, contratos documentados, falhas demonstradas e eventos auditáveis. Módulos futuros permanecem indisponíveis até suas dependências; dados simulados precisam de identificação.

**Premissas a validar:** fontes acessíveis, papéis humanos, volumes e cobertura das integrações. Mudanças nessas premissas reabrem as stories afetadas antes de ampliar o escopo.

