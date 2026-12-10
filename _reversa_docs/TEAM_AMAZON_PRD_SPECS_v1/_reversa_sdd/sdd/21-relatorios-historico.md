# SPEC-21 — Relatórios, resultados e histórico auditável

**Status:** PLANEJADO — especificação proposta, sem implementação ou integração validada.
**Versão:** 1.0 — 8 de dezembro de 2026.
**Fonte conceitual:** seções 15, 26 e 27.
**Rota proposta:** `/relatorios; /historico`.
**Dependências de capacidade:** SPEC-01, SPEC-09, SPEC-05, SPEC-06, SPEC-08 e SPEC-10.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo e fronteira

**Componentes reutilizáveis:** SPEC-40, SPEC-41, SPEC-42 e SPEC-44. Exportar apenas o escopo autorizado e informar filtros, período e cobertura do relatório.

Consolidar evolução comercial e trilha do trabalho sem misturar atividade com resultado. O gestor deve reproduzir a origem de uma decisão e entender a qualidade dos números apresentados.

**Inclui:** Relatórios de negócio e trabalho, timeline de alterações, consulta de decisões e exportação autorizada.

**Não inclui:** Contabilidade oficial, causalidade presumida ou exportação irrestrita de dados sensíveis.

## 2. Elementos da página

| Elemento | Conteúdo e regra |
|---|---|
| E-21-01 — Seleção do relatório | Tipo, contexto, período, moeda, definições e cobertura. |
| E-21-02 — Resumo de resultado | Saúde, tráfego, conversão, Ads e margem conforme módulos e fontes. |
| E-21-03 — Trabalho | Casos, pendências, tempo em etapa, dependências e falhas. |
| E-21-04 — Timeline | Ator, objeto, versão, motivo, autorização, execução e verificação. |
| E-21-05 — Exportação | Escopo, formato, geração, acesso temporário e proteção de conteúdo. |

## 3. Requisitos funcionais e permissões

- **RF-21-01:** Correções preservam registro anterior e apontam substituição.
- **RF-21-02:** Agrupar contas/moedas exige regra explícita de consolidação.
- **RF-21-03:** Relatório traz fonte e atualização de seus blocos.
- **RF-21-04:** Exportação reaplica permissões e não inclui segredos ou dados pessoais desnecessários.

Leitura exige acesso à conta e ao objeto; alterações exigem competência específica reaplicada no servidor. Links profundos não contornam restrições. A interface informa o motivo de uma ação indisponível sem expor informações de outra conta.

## 4. Dados, contratos e estados

ReportDefinition, ReportSnapshot, AuditEvent, DecisionTrace e ExportJob; exportação solicitada, gerando, pronta, falhou e expirada.

**Contrato interno proposto:** GerarRelatorio(definitionId,contexto,period); ConsultarHistorico(filters,cursor); ConsultarTrilha(objectId); SolicitarExportacao(reportId,scope); ObterArquivo(exportId).

Estes contratos descrevem a aplicação Team Amazon, sem afirmar endpoints externos disponíveis. Consultas carregam contexto autorizado; comandos carregam correlação e versão esperada. Conflito não sobrescreve alterações silenciosamente.

## 5. Estados de interface e requisitos não funcionais

- Carregamento tem indicação textual; estado vazio explica ausência e próxima ação. Erro parcial preserva blocos válidos e permite recuperação localizada.
- Dados atrasados exibem atualização; acesso negado não revela o conteúdo. Falha de rede não gera sucesso fictício nem repetição cega de comando.
- Filtros e contexto acompanham a navegação. Listas extensas usam paginação; troca de contexto descarta respostas de consultas antigas.
- Teclado, foco visível, rótulos, erros ligados aos campos e informação independente de cores são obrigatórios. Em telas estreitas, manter conteúdo e ações críticos acessíveis.
- Metas quantitativas de desempenho serão medidas no piloto; diferenciar espera local e processamento externo.

## 6. Stories e sprints

Estimativas relativas e provisórias. Sprints indicam sequência, sem calendário ou capacidade contratada. Dependências do mesmo sprint exigem execução sequencial. A disponibilidade dos domínios acima precede a story que os utiliza.

### US-21-01 — Consultar histórico de trabalho

**Sprint:** S14
**Etapa:** F07
**Prioridade:** P0
**Pontos:** 3
**Dependências:** Nenhuma story interna; observar dependências de capacidade.

Como gestor, quero seguir a trilha de uma alteração, para entender quem decidiu e por quê.

**Critérios de aceitação:**

1. Dada alteração executada, quando abro histórico, então alcanço proposta, decisão, execução e verificação.
2. Dado evento de outra conta, quando aplico filtro amplo, então ele não é retornado.

**Tarefas:** Criar timeline por cursor, filtros e links de correlação.

**Evidência de entrega:** Trilha auditável completa e isolamento de consulta demonstrados.

### US-21-02 — Emitir relatório operacional do MVP

**Sprint:** S14
**Etapa:** F07
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-21-01; observar dependências de capacidade.

Como gestor, quero ver casos e impedimentos, para acompanhar recuperação.

**Critérios de aceitação:**

1. Dado período selecionado, quando gero resumo, então casos e estados correspondem ao mesmo recorte.
2. Dada fonte com falha, quando gero, então relatório indica cobertura parcial sem ocultar o erro.

**Tarefas:** Criar definição inicial, snapshot e metadados de cobertura.

**Evidência de entrega:** Relatório reconciliado com casos controlados e fonte indisponível.

### US-21-03 — Comparar resultados e limitações

**Sprint:** S21
**Etapa:** F14
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-21-02; observar dependências de capacidade.

Como analista, quero comparar desempenho e intervenções, para avaliar evolução com rigor.

**Critérios de aceitação:**

1. Dadas métricas compatíveis, quando comparo períodos, então fórmulas e mudanças relevantes ficam visíveis.
2. Dadas moedas incompatíveis sem conversão definida, quando consolido, então o sistema recusa o total agregado.

**Tarefas:** Integrar métricas maduras, interferências e avaliações de experimentos.

**Evidência de entrega:** Relatório comercial com comparação válida e consolidação inválida bloqueada.

### US-21-04 — Exportar escopo autorizado

**Sprint:** S21
**Etapa:** F14
**Prioridade:** P1
**Pontos:** 3
**Dependências:** US-21-03; observar dependências de capacidade.

Como auditor, quero obter relatório e trilha permitidos, para revisar fora da aplicação.

**Critérios de aceitação:**

1. Dado relatório autorizado, quando exporto, então arquivo inclui contexto, período e definições.
2. Dada revogação de acesso antes do download, quando abro o arquivo, então autorização é reavaliada e acesso negado.

**Tarefas:** Gerar trabalho assíncrono, arquivo com expiração e registro do download.

**Evidência de entrega:** Exportação com ausência de segredos e download recusado após revogação.

## 7. Validação e Definition of Done

Demonstrar os cenários das quatro stories, autorização no servidor, troca de contexto, estados indisponíveis e navegação por teclado. Registrar resultados por story e divergências. Não executar mudanças externas de demonstração sem autorização.

Concluir somente com critérios aceitos, contratos documentados, falhas demonstradas e eventos auditáveis. Módulos futuros permanecem indisponíveis até suas dependências; dados simulados precisam de identificação.

**Premissas a validar:** fontes acessíveis, papéis humanos, volumes e cobertura das integrações. Mudanças nessas premissas reabrem as stories afetadas antes de ampliar o escopo.

