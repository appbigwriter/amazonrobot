# SPEC-12 — Dashboard e visão geral

**Status:** PLANEJADO — especificação proposta, sem implementação ou integração validada.
**Versão:** 1.0 — 8 de dezembro de 2026.
**Fonte conceitual:** seções 16, 17, 18 e 27.
**Rota proposta:** `/visao-geral`.
**Dependências de capacidade:** SPEC-01, SPEC-05, SPEC-06, SPEC-07 e SPEC-09.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo e fronteira

**Componentes reutilizáveis:** SPEC-39, SPEC-40, SPEC-41, SPEC-42, SPEC-44 e SPEC-45. A página usa os contratos entregues e mantém o aceite da jornada de gestão; o componente não substitui autorização do servidor.

Responder o que impede vendas, o que os agentes fazem, quais decisões aguardam o gestor e quais efeitos foram observados. O resumo deve permitir chegar à evidência e à ação correspondente.

**Inclui:** Indicadores, problemas, aprovações, trabalho, resultados e saúde de fontes com período e contexto.

**Não inclui:** Nota opaca de saúde, previsão garantida ou agregação silenciosa de moedas.

## 2. Elementos da página

| Elemento | Conteúdo e regra |
|---|---|
| E-12-01 — Contexto | Conta, marketplace, moeda, fuso e período. |
| E-12-02 — Indicadores | Receita, pedidos, visitas, conversão, margem e Ads conforme cobertura; fonte e definição acessíveis. |
| E-12-03 — Problemas | Prioridade, alcance e link ao caso. |
| E-12-04 — Decisões e trabalho | Filas distintas, com responsável e próxima ação. |
| E-12-05 — Resultados e dados | Efeito observado e limitações; falha técnica separada de problema comercial. |

## 3. Requisitos funcionais e permissões

- **RF-12-01:** Indisponível não é zero e não gera variação calculada.
- **RF-12-02:** Comparações usam mesma definição e expõem diferenças de cobertura.
- **RF-12-03:** Margem incompleta é estimada e lista custos ausentes.
- **RF-12-04:** Não usar tráfego pago como substituto de exposição orgânica.

Leitura exige acesso à conta e ao objeto; alterações exigem competência específica reaplicada no servidor. Links profundos não contornam restrições. A interface informa o motivo de uma ação indisponível sem expor informações de outra conta.

## 4. Dados, contratos e estados

DashboardSnapshot, MetricCard, PriorityCase, PendingDecision e SourceHealth; estados carregando, parcial, atualizado, desatualizado e indisponível.

**Contrato interno proposto:** ConsultarVisaoGeral(contexto, period, filters) retorna snapshotId, cards, queues, sources, generatedAt e coverage; cada card inclui status, value opcional, definitionId e evidenceLinks.

Estes contratos descrevem a aplicação Team Amazon, sem afirmar endpoints externos disponíveis. Consultas carregam contexto autorizado; comandos carregam correlação e versão esperada. Conflito não sobrescreve alterações silenciosamente.

## 5. Estados de interface e requisitos não funcionais

- Carregamento tem indicação textual; estado vazio explica ausência e próxima ação. Erro parcial preserva blocos válidos e permite recuperação localizada.
- Dados atrasados exibem atualização; acesso negado não revela o conteúdo. Falha de rede não gera sucesso fictício nem repetição cega de comando.
- Filtros e contexto acompanham a navegação. Listas extensas usam paginação; troca de contexto descarta respostas de consultas antigas.
- Teclado, foco visível, rótulos, erros ligados aos campos e informação independente de cores são obrigatórios. Em telas estreitas, manter conteúdo e ações críticos acessíveis.
- Metas quantitativas de desempenho serão medidas no piloto; diferenciar espera local e processamento externo.

## 6. Stories e sprints

Estimativas relativas e provisórias. Sprints indicam sequência, sem calendário ou capacidade contratada. Dependências do mesmo sprint exigem execução sequencial. A disponibilidade dos domínios acima precede a story que os utiliza.

### US-12-01 — Exibir indicadores rastreáveis

**Sprint:** S12
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 5
**Dependências:** Nenhuma story interna; observar dependências de capacidade.

Como gestor, quero consultar valores com suas fontes, para interpretar desempenho corretamente.

**Critérios de aceitação:**

1. Dado snapshot válido, quando abro um cartão, então vejo valor, período, fórmula e fonte correspondentes.
2. Dada ausência de visitas, quando renderizo conversão, então vejo indisponível sem taxa artificial.

**Tarefas:** Integrar snapshots, mapear estados e construir painel de definição.

**Evidência de entrega:** Conferência com dataset controlado incluindo denominador ausente.

### US-12-02 — Priorizar problemas e decisões

**Sprint:** S12
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-12-01; observar dependências de capacidade.

Como gestor, quero ver o que exige atenção, para agir no que importa.

**Critérios de aceitação:**

1. Dado caso crítico e aprovação pendente, quando abro a página, então aparecem em blocos distintos com destino correto.
2. Dada proposta sem permissão de leitura, quando consulto a fila, então seu conteúdo não é exposto.

**Tarefas:** Consultar filas autorizadas, ordenar criticidade e criar links profundos.

**Evidência de entrega:** Percurso alerta-caso-evidência e isolamento entre usuários.

### US-12-03 — Acompanhar trabalho e resultados

**Sprint:** S14
**Etapa:** F07
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-12-02; observar dependências de capacidade.

Como gestor, quero ver próxima ação e efeito observado, para distinguir esforço de resultado.

**Critérios de aceitação:**

1. Dada tarefa em verificação, quando vejo trabalho recente, então não aparece como correção concluída.
2. Dado resultado com amostra insuficiente, quando consulto, então sua conclusão é inconclusiva.

**Tarefas:** Relacionar tarefas, execuções e resultados; mostrar responsável e próxima ação.

**Evidência de entrega:** Demonstração de tarefa enviada, verificação pendente e avaliação inconclusiva.

### US-12-04 — Tratar atraso e falha parcial

**Sprint:** S14
**Etapa:** F07
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-12-03; observar dependências de capacidade.

Como gestor, quero perceber dados atrasados, para evitar decisões com informação antiga.

**Critérios de aceitação:**

1. Dada falha em Ads e catálogo atualizado, quando abro a página, então catálogo permanece legível e Ads indica falha.
2. Dada troca de marketplace, quando consulta anterior retorna, então não substitui os dados do contexto atual.

**Tarefas:** Implementar estados por bloco, descarte de respostas antigas e filtros em URL.

**Evidência de entrega:** Simulação de falha parcial e consultas fora de ordem sem mistura de conta.

## 7. Validação e Definition of Done

Demonstrar os cenários das quatro stories, autorização no servidor, troca de contexto, estados indisponíveis e navegação por teclado. Registrar resultados por story e divergências. Não executar mudanças externas de demonstração sem autorização.

Concluir somente com critérios aceitos, contratos documentados, falhas demonstradas e eventos auditáveis. Módulos futuros permanecem indisponíveis até suas dependências; dados simulados precisam de identificação.

**Premissas a validar:** fontes acessíveis, papéis humanos, volumes e cobertura das integrações. Mudanças nessas premissas reabrem as stories afetadas antes de ampliar o escopo.

