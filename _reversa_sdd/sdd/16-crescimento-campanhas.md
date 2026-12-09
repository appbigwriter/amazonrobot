# SPEC-16 — Crescimento e gestão de campanhas

**Status:** PLANEJADO — especificação proposta, sem implementação ou integração validada.
**Versão:** 1.0 — 8 de dezembro de 2026.
**Fonte conceitual:** seções 7.9, 12.4, 21, 23 e 27.
**Rota proposta:** `/crescimento; /crescimento/campanhas/:campaignId`.
**Dependências de capacidade:** SPEC-01, SPEC-09, SPEC-05, SPEC-07, SPEC-08 e SPEC-34; SPEC-36 para experimentos em F13.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo e fronteira

**Componentes reutilizáveis:** SPEC-40, SPEC-41, SPEC-43 e SPEC-46. O indicador de orçamento informa exposição; limites e execução permanecem em SPEC-07/08/34.

Apresentar oportunidades, campanhas e testes relacionando aquisição e resultado econômico. Distinguir sugestão, configuração aprovada, execução e desempenho maduro.

**Inclui:** Oportunidades, campanhas, preparação de testes, ajustes, orçamento e avaliação.

**Não inclui:** Expansão automática de gasto, causalidade garantida e formatos não validados.

## 2. Elementos da página

| Elemento | Conteúdo e regra |
|---|---|
| E-16-01 — Oportunidades | Evidência, benefício esperado, esforço, custo, dependência e próxima ação. |
| E-16-02 — Campanhas | Produto, objetivo, estado observado, gasto e maturidade; filtros e paginação. |
| E-16-03 — Proposta | Produtos, segmentação, lances, orçamento, duração e critérios de parada. |
| E-16-04 — Economia | Realizado, reservado, limite e saldo; margem e custos faltantes. |
| E-16-05 — Resultados | Métricas atribuídas, janela de atribuição, experimento e limitações. |

## 3. Requisitos funcionais e permissões

- **RF-16-01:** Produto exige aptidão, elegibilidade e capacidade verificadas.
- **RF-16-02:** Orçamento de Ads é separado de IA.
- **RF-16-03:** Ajuste fora de limite vira proposta pendente.
- **RF-16-04:** Dados imaturos não geram conclusão final automática.

Leitura exige acesso à conta e ao objeto; alterações exigem competência específica reaplicada no servidor. Links profundos não contornam restrições. A interface informa o motivo de uma ação indisponível sem expor informações de outra conta.

## 4. Dados, contratos e estados

Opportunity, Campaign, CampaignProposal, BudgetReservation, ExperimentReference e MetricWindow; estados proposto, aguardando aprovação, enviado, ativo observado, pausado observado e desconhecido.

**Contrato interno proposto:** ListarCrescimento(contexto, period, cursor); ConsultarCampanha(id); PrepararCampanha(input, economicVersion); SolicitarAjuste(id, expectedVersion, proposal). Reserva e execução pertencem às SPEC-07/08.

Estes contratos descrevem a aplicação Team Amazon, sem afirmar endpoints externos disponíveis. Consultas carregam contexto autorizado; comandos carregam correlação e versão esperada. Conflito não sobrescreve alterações silenciosamente.

## 5. Estados de interface e requisitos não funcionais

- Carregamento tem indicação textual; estado vazio explica ausência e próxima ação. Erro parcial preserva blocos válidos e permite recuperação localizada.
- Dados atrasados exibem atualização; acesso negado não revela o conteúdo. Falha de rede não gera sucesso fictício nem repetição cega de comando.
- Filtros e contexto acompanham a navegação. Listas extensas usam paginação; troca de contexto descarta respostas de consultas antigas.
- Teclado, foco visível, rótulos, erros ligados aos campos e informação independente de cores são obrigatórios. Em telas estreitas, manter conteúdo e ações críticos acessíveis.
- Metas quantitativas de desempenho serão medidas no piloto; diferenciar espera local e processamento externo.

## 6. Stories e sprints

Estimativas relativas e provisórias. Sprints indicam sequência, sem calendário ou capacidade contratada. Dependências do mesmo sprint exigem execução sequencial. A disponibilidade dos domínios acima precede a story que os utiliza.

### US-16-01 — Consultar campanhas e qualidade

**Sprint:** S20
**Etapa:** F12
**Prioridade:** P1
**Pontos:** 5
**Dependências:** Nenhuma story interna; observar dependências de capacidade.

Como gestor, quero consultar desempenho contextualizado, para avaliar aquisição.

**Critérios de aceitação:**

1. Dada campanha madura, quando filtro período, então métricas usam janela e moeda compatíveis.
2. Dado dado atrasado, quando abro campanha, então vejo atraso e não desempenho zero.

**Tarefas:** Criar lista/detalhe, definições, atribuição e atualização.

**Evidência de entrega:** Campanhas com dados maduros, atrasados e ausentes distinguíveis.

### US-16-02 — Preparar teste limitado

**Sprint:** S20
**Etapa:** F12
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-16-01; observar dependências de capacidade.

Como responsável por aquisição, quero preparar campanha com limites, para testar demanda com controle.

**Critérios de aceitação:**

1. Dado produto apto e modelo econômico válido, quando salvo, então segmentação, orçamento e critérios ficam explícitos.
2. Dado estoque não confirmado, quando avanço, então pendência impede envio e identifica responsável.

**Tarefas:** Criar construtor, verificações de prontidão e critérios de continuidade.

**Evidência de entrega:** Proposta completa e bloqueio operacional reproduzidos.

### US-16-03 — Acompanhar gasto e ajustes

**Sprint:** S21
**Etapa:** F12
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-16-02; observar dependências de capacidade.

Como gestor, quero ver limites agregados, para evitar exceder autorização.

**Critérios de aceitação:**

1. Dadas reservas concorrentes, quando consulto saldo, então realizado e reservado são separados no cálculo.
2. Dado ajuste acima do teto, quando solicito execução, então encaminho à aprovação sem modificar campanha.

**Tarefas:** Integrar orçamento, diff de ajuste e estados de execução.

**Evidência de entrega:** Ajustes permitido e excedente com regra e resultado auditados.

### US-16-04 — Relacionar experimento e decisão

**Sprint:** S21
**Etapa:** F13
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-16-03; observar dependências de capacidade.

Como analista, quero avaliar hipóteses com critérios, para decidir continuidade.

**Critérios de aceitação:**

1. Dado teste com linha de base, quando avalio, então resultado e custos ficam ligados à oportunidade.
2. Dada amostra insuficiente, quando finalizo, então conclusão fica inconclusiva com próximo passo.

**Tarefas:** Integrar SPEC-36, interferências e decisão manter/ajustar/interromper.

**Evidência de entrega:** Experimento navegável da hipótese à decisão inconclusiva.

## 7. Validação e Definition of Done

Demonstrar os cenários das quatro stories, autorização no servidor, troca de contexto, estados indisponíveis e navegação por teclado. Registrar resultados por story e divergências. Não executar mudanças externas de demonstração sem autorização.

Concluir somente com critérios aceitos, contratos documentados, falhas demonstradas e eventos auditáveis. Módulos futuros permanecem indisponíveis até suas dependências; dados simulados precisam de identificação.

**Premissas a validar:** fontes acessíveis, papéis humanos, volumes e cobertura das integrações. Mudanças nessas premissas reabrem as stories afetadas antes de ampliar o escopo.

