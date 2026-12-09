# SPEC-05 — Métricas, qualidade e camada analítica

**Status:** 🟡 PLANEJADO — especificação para implementação futura.  
**Versão:** 1.0 · **Data:** 8 de dezembro de 2026.  
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 10, 18, 27 e 28.  
**Dependências de capacidade:** SPEC-02, SPEC-03 e SPEC-04.  
**Responsável de produto:** gestor da operação; responsável técnico a designar.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## Objetivo e resultado esperado

Produzir indicadores reproduzíveis e explicar limitações. Diferenciar ausência, zero, estimativa, defasagem e incompatibilidade de escopo. Não fabricar métricas orgânicas a partir de relatórios publicitários.

## Escopo e limites

Dicionário, normalização, séries, cálculos e qualidade. Fora: metas comerciais garantidas, volume de busca sem fonte e atribuição causal automática.

Tecnologia, credenciais e limites numéricos não confirmados são premissas a validar. Os contratos abaixo são internos propostos, não endpoints oficiais da Amazon. Nenhuma conexão ou alteração externa foi realizada na elaboração desta spec.

## Elementos e requisitos funcionais

| Elemento | Nome | Comportamento |
|---|---|---|
| E-05-01 | Dicionário de métricas | Nome, fórmula, unidade, fonte, dimensões, denominadores, janela de atribuição e vigência. |
| E-05-02 | Observações e séries | Valores por contexto, produto, período, moeda e fonte com situação de qualidade e datas de coleta/observação. |
| E-05-03 | Consulta analítica | Filtros e comparabilidade explícitos; indicadores derivados carregam referências das entradas e fórmula. |

- **RF-05-01:** Divisão por zero retorna não calculável com razão.
- **RF-05-02:** Ausências não viram zero nem entram como zero em médias.
- **RF-05-03:** Moedas distintas não são somadas sem conversão explícita.
- **RF-05-04:** CTR, CPC, ACoS, ROAS e TACoS exigem escopos compatíveis.
- **RF-05-05:** Pedidos por clique e unidades por sessão são definições diferentes.
- **RF-05-06:** Margem identifica os custos incluídos e faltantes e fica estimada quando incompleta.

## Contratos, entidades e estados

MetricDefinition = {id, revision, formula, unit, dimensions, required_inputs, attribution_window?, source}. MetricValue = {definition_id, scope, period, value?, status, currency?, evidence_ids, refreshed_at}. QueryMetrics retorna values e warnings. Status: available, missing, stale, partial, estimated e not_calculable; a estimativa também identifica sua qualidade e método.

Comandos devem carregar correlação, contexto autorizado e versão quando houver alteração concorrente. Respostas separam resultado, avisos e impedimentos. Datas de observação, envio e confirmação são distintas; a UI não pode inferir sucesso externo a partir de um resultado local.

## Erros e requisitos não funcionais

INCOMPATIBLE_SCOPE impede agregação enganosa. MISSING_DENOMINATOR marca não calculável. ATTRIBUTION_PENDING informa maturação. SOURCE_REVISED preserva revisão da série.

Cálculo é determinístico por entradas e versão da fórmula. Arredondamento é de apresentação; precisão e unidades são preservadas. Metas de latência e volume dependem do dimensionamento; registrar consultas e cobertura para medir antes de prometer SLO.

## Stories e alocação de sprint

Pontos são estimativas relativas preliminares, sem equivalência com horas ou compromisso de prazo. Dependências de capacidade precisam estar disponíveis antes do aceite da story, exceto spikes independentes. Dentro da mesma sprint, ordenar dependências antes de consumidoras.

### US-05-01 — Definir dicionário de indicadores

**Sprint:** S04
**Etapa:** F03
**Prioridade:** P0  
**Pontos:** 3  
**Dependências:** Nenhuma.

Como analista, quero documentar fórmulas e fontes para que todos interpretem a mesma métrica.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dada definição de conversão, quando consultá-la, então numerador, denominador, escopo e fonte estão explícitos.
- **Dado/Quando/Então — falha ou limite:** Dado pedido de usar unidades por sessão como pedidos por clique, quando validar, então aponta incompatibilidade.

**Tarefas técnicas:** Versionar definições; mapear fontes; criar unidades e dimensões; documentar atribuição.

**Evidência de entrega:** Dicionário com CTR, CPC, conversão, ACoS, ROAS, TACoS e contribuição.

### US-05-02 — Preservar qualidade das séries

**Sprint:** S04
**Etapa:** F03
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-05-01.

Como gestor, quero distinguir zero, ausente e atrasado para decidir com informação correta.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado zero pedidos confirmado pela fonte, quando consultar, então mostra zero com proveniência.
- **Dado/Quando/Então — falha ou limite:** Dado período sem relatório, quando consultar, então mostra indisponível e não queda de cem por cento.

**Tarefas técnicas:** Normalizar períodos/moedas; registrar status/completude; definir defasagem por fonte.

**Evidência de entrega:** Série com zero, lacuna, parcial e atrasado tratados distintamente.

### US-05-03 — Calcular indicadores rastreáveis

**Sprint:** S04
**Etapa:** F03
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-05-01, US-05-02.

Como financeiro, quero abrir componentes de indicadores para conferir publicidade e margem.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dadas entradas compatíveis de gasto e vendas atribuídas, quando calcular ACoS, então retorna fórmula, valores e referências.
- **Dado/Quando/Então — falha ou limite:** Dado gasto positivo e vendas atribuídas zero, quando calcular ACoS, então retorna não calculável e preserva o gasto.

**Tarefas técnicas:** Implementar cálculo versionado; tratar denominadores; manter precisão; separar margem estimada de apurada.

**Evidência de entrega:** Resultados comparados a cálculo manual e explicação de caso sem denominador.

### US-05-04 — Comparar períodos com ressalvas

**Sprint:** S04
**Etapa:** F03
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-05-02, US-05-03.

Como gestor, quero comparar períodos equivalentes para avaliar mudanças sem misturar escopos.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dados períodos compatíveis, quando comparar, então mostra variação, cobertura e atualização.
- **Dado/Quando/Então — falha ou limite:** Dadas moedas distintas ou atribuição não maturada, quando comparar, então impede soma ou registra ressalva conforme definição.

**Tarefas técnicas:** Criar consulta contextual; propagar avisos; versionar revisão de fonte; testar filtros e agregação.

**Evidência de entrega:** Consulta reproduzível com detalhamento e comparação incompatível recusada.

## Validação e Definition of Done

- Demonstrar sucesso e falha de cada story com dados de teste identificados.
- Conferir isolamento, permissões e ausência de exposição indevida nos contratos afetados.
- Verificar requisitos funcionais e vincular evidências às stories.
- Documentar configuração, limites, erros e dependências ainda não habilitadas.
- Não substituir pendência externa por dado fictício ou declaração de sucesso.
- Aceitar cada incremento somente após seus critérios; stories de releases futuras permanecem planejadas.
