# SPEC-18 — Oferta, logística e finanças do produto

**Status:** PLANEJADO — especificação proposta, sem implementação ou integração validada.
**Versão:** 1.0 — 8 de dezembro de 2026.
**Fonte conceitual:** seções 7.7, 7.8, 20 e 27.
**Rota proposta:** `/produtos/:productId/operacao`.
**Dependências de capacidade:** SPEC-01, SPEC-09, SPEC-32, SPEC-33 e SPEC-07/08 para alterações.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo e fronteira

**Componentes reutilizáveis:** SPEC-40, SPEC-41, SPEC-46 e SPEC-47. Custos incompletos e estimativas continuam identificados no detalhe e no resumo.

Reunir a viabilidade comercial da oferta: disponibilidade, capacidade de atendimento e economia. Evitar que uma decisão de preço ou demanda ignore produção, frete ou custos.

**Inclui:** Ofertas, estoque, prazos, cobertura, cenários logísticos, ficha de custos, margem e propostas comerciais.

**Não inclui:** ERP completo, escrituração fiscal, preço automático irrestrito ou lucro líquido sem custos completos.

## 2. Elementos da página

| Elemento | Conteúdo e regra |
|---|---|
| E-18-01 — Oferta | SKU, preço, estoque, frete, prazo e estado observado por região consultada. |
| E-18-02 — Capacidade | Produção, expedição, ocupação e restrições por período. |
| E-18-03 — Custos | Componentes, unidade, moeda, vigência, origem e custos ausentes. |
| E-18-04 — Cenários | Alternativas de preço e atendimento com contribuição estimada. |
| E-18-05 — Proposta | Antes/depois, produtos, período, limites e verificação. |

## 3. Requisitos funcionais e permissões

- **RF-18-01:** Preço inclui moeda e vigência; evitar mistura de bases.
- **RF-18-02:** Margem lista componentes, faltantes e hipóteses de alocação.
- **RF-18-03:** Estoque disponível e capacidade produtiva são grandezas distintas.
- **RF-18-04:** Aptidão para entrega pode depender da região observada.

Leitura exige acesso à conta e ao objeto; alterações exigem competência específica reaplicada no servidor. Links profundos não contornam restrições. A interface informa o motivo de uma ação indisponível sem expor informações de outra conta.

## 4. Dados, contratos e estados

SellerOffer, StockSnapshot, CapacityPlan, DeliveryObservation, CostModel, PricingScenario e CommercialProposal; custos rascunho/validado/vencido.

**Contrato interno proposto:** ConsultarOperacaoProduto(id, contexto); SalvarCusto(id, component, expectedVersion); SimularCenario(id, assumptions); PrepararAlteracaoComercial(scenarioId). Resposta inclui coverage, missingCosts e economicVersion.

Estes contratos descrevem a aplicação Team Amazon, sem afirmar endpoints externos disponíveis. Consultas carregam contexto autorizado; comandos carregam correlação e versão esperada. Conflito não sobrescreve alterações silenciosamente.

## 5. Estados de interface e requisitos não funcionais

- Carregamento tem indicação textual; estado vazio explica ausência e próxima ação. Erro parcial preserva blocos válidos e permite recuperação localizada.
- Dados atrasados exibem atualização; acesso negado não revela o conteúdo. Falha de rede não gera sucesso fictício nem repetição cega de comando.
- Filtros e contexto acompanham a navegação. Listas extensas usam paginação; troca de contexto descarta respostas de consultas antigas.
- Teclado, foco visível, rótulos, erros ligados aos campos e informação independente de cores são obrigatórios. Em telas estreitas, manter conteúdo e ações críticos acessíveis.
- Metas quantitativas de desempenho serão medidas no piloto; diferenciar espera local e processamento externo.

## 6. Stories e sprints

Estimativas relativas e provisórias. Sprints indicam sequência, sem calendário ou capacidade contratada. Dependências do mesmo sprint exigem execução sequencial. A disponibilidade dos domínios acima precede a story que os utiliza.

### US-18-01 — Consultar oferta e capacidade

**Sprint:** S16
**Etapa:** F08
**Prioridade:** P1
**Pontos:** 5
**Dependências:** Nenhuma story interna; observar dependências de capacidade.

Como gestor, quero ver compra e atendimento, para avaliar prontidão real.

**Critérios de aceitação:**

1. Dadas ofertas e região consultada, quando abro a página, então vejo estoque, frete, prazo e data da observação.
2. Dado prazo desconhecido, quando consulto, então não aparece entrega imediata presumida.

**Tarefas:** Integrar ofertas, disponibilidade e capacidade; destacar grandezas distintas.

**Evidência de entrega:** Produto com estoque e produção limitada representado corretamente.

### US-18-02 — Compor modelo de custos

**Sprint:** S17
**Etapa:** F08
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-18-01; observar dependências de capacidade.

Como responsável financeiro, quero validar custos por produto, para obter contribuição rastreável.

**Critérios de aceitação:**

1. Dadas taxas e custos válidos, quando salvo modelo, então moeda, vigência e componentes ficam registrados.
2. Dado custo logístico ausente, quando calculo, então margem aparece estimada com lacuna explícita.

**Tarefas:** Criar componentes versionados, faltantes e cálculo transparente.

**Evidência de entrega:** Modelo completo e incompleto comparados com memória de cálculo.

### US-18-03 — Comparar preço e logística

**Sprint:** S18
**Etapa:** F09
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-18-02; observar dependências de capacidade.

Como gestor, quero simular alternativas, para equilibrar prazo e margem.

**Critérios de aceitação:**

1. Dado mesmo produto, quando comparo dois cenários, então custos e hipóteses de cada alternativa ficam lado a lado.
2. Dada modalidade incompatível com produto personalizado, quando seleciono, então o cenário é bloqueado com regra aplicável.

**Tarefas:** Criar simulações sem efeito externo e comparar sensibilidade.

**Evidência de entrega:** Cenários com base comum e alternativa incompatível demonstrados.

### US-18-04 — Preparar mudança comercial controlada

**Sprint:** S18
**Etapa:** F09
**Prioridade:** P1
**Pontos:** 3
**Dependências:** US-18-03; observar dependências de capacidade.

Como aprovador, quero revisar preço ou prazo proposto, para autorizar impacto conhecido.

**Critérios de aceitação:**

1. Dado cenário válido, quando preparo alteração, então vejo antes/depois, vigência, margem e plano de conferência.
2. Dado modelo de custo vencido, quando tento publicar preço, então preciso revalidar os dados críticos.

**Tarefas:** Construir diff comercial, integrar aprovação e histórico da oferta.

**Evidência de entrega:** Proposta revisável com recusa de execução sobre modelo vencido.

## 7. Validação e Definition of Done

Demonstrar os cenários das quatro stories, autorização no servidor, troca de contexto, estados indisponíveis e navegação por teclado. Registrar resultados por story e divergências. Não executar mudanças externas de demonstração sem autorização.

Concluir somente com critérios aceitos, contratos documentados, falhas demonstradas e eventos auditáveis. Módulos futuros permanecem indisponíveis até suas dependências; dados simulados precisam de identificação.

**Premissas a validar:** fontes acessíveis, papéis humanos, volumes e cobertura das integrações. Mudanças nessas premissas reabrem as stories afetadas antes de ampliar o escopo.

