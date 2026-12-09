# SPEC-40 — Elemento indicador de métrica e proveniência

**Status:** PLANEJADO — contrato proposto, sem componente implementado.
**Versão:** 1.0 — 8 de dezembro de 2026.
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 18, 27 e 36.2; [PRD](../prd.md), seções 8, 11, 12 e 15.
**Dependências de capacidade:** SPEC-09; SPEC-05 para integração real após F03. Stories F02 usam fixtures tipadas de demonstração, sem aceitar cálculo ou conexão..

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo, fronteira e reutilização

Apresentar valor, unidade, qualidade e origem sem confundir ausência e zero. O componente comunica um resultado recebido e permite consultar sua definição; não decide fórmulas nem calcula agregações.

**Inclui:** Cartão/linha compacta, status de qualidade, comparação recebida e detalhamento de proveniência.
**Não inclui:** Cálculo de ACoS, conversão, margem, câmbio ou meta comercial; pertencem ao domínio analítico.

SPEC-09 mantém registro, tokens visuais e convenções do design system. Esta spec define o comportamento especializado do elemento. Páginas consumidoras adaptam seus dados e eventos sem duplicar a lógica fundamental. O servidor continua responsável por acesso e decisões.

## 2. Partes relevantes e requisitos

| Elemento | Responsabilidade |
|---|---|
| E-40-01 — Valor | Valor opcional, unidade, moeda e precisão de apresentação. |
| E-40-02 — Qualidade | Disponível, parcial, estimado, atrasado, ausente ou não calculável com motivo. |
| E-40-03 — Proveniência | Período, atualização, definição, método e referência à fonte. |

- **RF-40-01:** Zero válido é exibido como zero; valor ausente não gera zero.
- **RF-40-02:** Comparação só aparece quando o consumidor declara escopos compatíveis.
- **RF-40-03:** Margem estimada identifica componentes ausentes e método.
- **RF-40-04:** Arredondamento visual não altera valor bruto nem fórmula de origem.

## 3. Contrato interno de composição

MetricIndicatorProps = {metricId,definitionRevision,label,value?,unit,currency?,status,freshness:fresh|stale|unknown,period,refreshedAt?,sourceRefs,method?,missingInputs?,comparison?:{value,unit,comparable,reason?},loading,error?}. Qualidade e frescor são eixos distintos. Fixtures F02 usam este contrato sem serviço analítico.

Eventos: definitionRequested({metricId,definitionRevision}); evidenceRequested({sourceRef,contextId}); refreshRequested({metricId,requestId}). Eventos apenas solicitam abertura ou atualização ao consumidor, respeitando acesso no servidor.

Props são imutáveis; eventos expressam intenção. Confirmação vem do consumidor, sem conceder autorização ou capacidade externa.

## 4. Estados, erros e acessibilidade

Carregando não mostra variação antiga como atual. Em falha com último valor, exibir valor e data como desatualizados; em falha sem valor, indicar indisponibilidade. Parcial/estimado pode coexistir com defasagem e deve preservar ambas as ressalvas.

Nome, valor, unidade e qualidade formam leitura acessível consistente. Detalhamento abre por teclado e devolve foco ao cartão. Gráfico decorativo tem alternativa textual; atualização não deve anunciar repetidamente todos os valores.

Falha não deve anunciar sucesso. Testar desktop e viewport estreito, sem esconder contexto ou ação essencial. Valores e rótulos devem ser localizáveis. Conteúdo não pode depender apenas de cor.

## 5. Stories e sprints

Pontos relativos e provisórios; sprints indicam ordem, sem datas. Dependências de capacidade precedem integração real. Um exemplo isolado usa dados de demonstração explicitamente identificados e não satisfaz aceite de uma conexão externa.

### US-40-01 — Definir valor e estados tipados

**Sprint:** S03
**Etapa:** F02
**Prioridade:** P0
**Pontos:** 3
**Dependências:** Nenhuma story interna; observar capacidades declaradas.

Como gestor, quero distinguir zero, ausência e estimativa, para interpretar corretamente o cartão.

**Critérios de aceitação:**

1. Dado valor zero com status disponível, quando renderizo fixture, então vejo zero e unidade.
2. Dado value ausente, quando renderizo, então vejo indisponível sem variação calculada.

**Tarefas:** Definir props, formatação e fixtures de todos estados.

**Evidência de entrega:** Catálogo tipado com zero, missing, not_calculable e estimated.

### US-40-02 — Exibir fonte e comparação compatível

**Sprint:** S03
**Etapa:** F02
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-40-01; observar capacidades declaradas.

Como analista, quero consultar origem e definição, para entender o número recebido.

**Critérios de aceitação:**

1. Dada comparação compatível, quando abro detalhe, então vejo período, revisão e fontes.
2. Dada comparação incompatível, quando renderizo, então omito variação e mostro o motivo.

**Tarefas:** Criar detalhe, eventos de proveniência e guarda de comparação.

**Evidência de entrega:** Harness com eventos e comparação recusada, sem cálculo de domínio.

### US-40-03 — Integrar valores reais do domínio

**Sprint:** S11
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-40-02; observar capacidades declaradas.

Como gestor, quero ver métricas validadas, para acompanhar dados da operação.

**Critérios de aceitação:**

1. Dada resposta da SPEC-05, quando adapto valor, então estado e referências são preservados sem reinterpretação.
2. Dado denominador ausente, quando o domínio retorna não calculável, então cartão preserva esse motivo.

**Tarefas:** Criar adaptador de MetricValue e validar mapeamento de qualidade.

**Evidência de entrega:** Cartão integrado ao domínio após F03 com cobertura e fonte conferidas.

### US-40-04 — Validar atualização e acessibilidade

**Sprint:** S11
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-40-03; observar capacidades declaradas.

Como usuário de teclado, quero consultar valores em atraso e detalhes, para operar sem depender de cores.

**Critérios de aceitação:**

1. Dado detalhe aberto por teclado, quando fecho, então foco retorna e qualidade foi anunciada em texto.
2. Dada atualização falha com valor anterior, quando renderizo, então valor aparece datado e nunca como atualizado.

**Tarefas:** Testar estados parciais, precisão, anúncios e recuperação localizada.

**Evidência de entrega:** Roteiro de teclado e falha com último valor sem sucesso fictício.

## 6. Validação e Definition of Done

Demonstrar as quatro stories sem efeitos externos, com teclado, foco, atualização assíncrona e isolamento. Registrar estados, eventos e resultados.

Aceite exige contrato documentado, comportamento determinístico para as mesmas props e estados de falha reproduzíveis. A integração com uma página é evidência adicional, sem transferir para este elemento a responsabilidade pelo fluxo de negócio completo.

**Premissas:** biblioteca de UI, tokens, volumes e atualização a validar.

