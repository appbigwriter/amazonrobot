# SPEC-35 — Agente de Inteligência e Experimentação

**Status:** 🟡 PLANEJADO — proposta para implementação, sem validação da conta.  
**Versão:** 1.0 · **Data:** 2026-12-08 · **Responsável funcional:** Gestor e responsável analítico
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 7.10, 10, 18, 27 e 36.
**Dependências de capacidades:** SPEC-25, SPEC-26, SPEC-05. As dependências devem estar disponíveis antes da integração; atividades no mesmo sprint seguem essa ordem.
**Sprints:** S09, S10, S11. Capacidade de referência de 40 pontos, sujeita a calibração.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo, escopo e limites

Transformar dados disponíveis em diagnósticos e avaliações reproduzíveis, preservando limites de qualidade e causalidade.

**Inclui:** linha de base, consistência de métricas, análise de mudanças, relatórios e propostas de medição.

**Não inclui:** criação da infraestrutura de métricas, prova causal por simples comparação e estimativa não identificada.

**Premissas a validar:** volume e histórico podem ser insuficientes; nenhum mínimo estatístico universal será fixado sem desenho adequado.

## 2. Requisitos e elementos

- **RF-35-01:** Conferir fonte, período, moeda, fuso, denominador e atualização antes da análise.
- **RF-35-02:** Estabelecer linha de base e distinguir exposição, cliques, visitas, pedidos e contribuição.
- **RF-35-03:** Avaliar mudanças com possíveis interferências e permitir conclusão inconclusiva.
- **RF-35-04:** Gerar análise com método, dados, limitações, decisão recomendada e referências reproduzíveis.

| Elemento | Responsabilidade |
|---|---|
| E-35-01 — Verificador analítico | confere compatibilidade e cobertura. |
| E-35-02 — Construtor de linha de base | fixa situação anterior e variáveis relevantes. |
| E-35-03 — Avaliador de resultado | compara escopos e documenta incerteza. |

## 3. Entradas, saídas e contrato interno proposto

Recebe séries da SPEC-05, histórico de ações, produtos, casos e hipóteses. Análises devem usar versões identificáveis dos dados.

Contrato lógico interno, independente de endpoints externos. Identificadores são referências, não credenciais. Campos opcionais ausentes devem ser identificados; valores desconhecidos não são inventados.

```json
{
  "analysis_id": "id",
  "scope": {
    "account_id": "id",
    "marketplace_id": "id",
    "product_ids": []
  },
  "period": {
    "from": "ISO-8601",
    "to": "ISO-8601",
    "timezone": "contexto"
  },
  "metric_refs": [],
  "baseline_ref": "id",
  "method": "texto",
  "confounders": [],
  "result": {
    "classification": "supported|unsupported|inconclusive",
    "findings": [],
    "limitations": [],
    "next_action": "texto"
  }
}
```

Entrega linha de base, avaliação e critérios de medição para o Orquestrador. Relatórios derivados não substituem evidências originais.

## 4. Fluxo, estados e regras

Dados recebidos → qualidade avaliada → escopo fixado → análise → limitações → recomendação → registro do aprendizado.

- Ausente, zero e não calculável têm significados distintos.
- Uma mudança simultânea de preço pode interferir em avaliação de conteúdo.
- Não misturar CTR de Ads e conversão de sessão como se compartilhassem denominador.
- Resultado inconclusivo é válido e precisa de próximo passo proporcional.

## 5. Ferramentas, perguntas e handoffs

**Permitido:** consultar séries autorizadas, histórico e evidências; calcular e preparar avaliações.

**Proibido:** inventar exposição orgânica, afirmar causalidade sem desenho ou modificar fonte para melhorar resultado.

**Perguntas quando faltarem dados:** qual é a pergunta, qual período relevante e o que mudou junto? Quais produtos e métricas devem ser comparados?

**Encaminhamento e conflito:** Orquestrador recebe conclusões; Experimentos recebe desenho de avaliação; Finanças valida contribuição. Divergência entre fontes é investigada antes de sintetizar um número único.

**Conclusão do domínio:** avaliação reproduzível com limitações e decisão; dados insuficientes permanecem explícitos.

## 6. Falhas, requisitos não funcionais e validação

Períodos incompatíveis impedem comparação; dados atrasados indicam análise provisória; alteração da fonte invalida cache analítico afetado.

Preservar versões de dados e fórmulas; registrar filtros e escopo para reprodução; impedir acesso analítico cruzado a contas.

**Avaliação positiva:** queda de visitas e estoque interrompido no mesmo período produzem avaliação com interferência identificada.

**Avaliação negativa:** subida de vendas após várias mudanças não é atribuída exclusivamente a um novo título.

## 7. Stories e planejamento por sprint

### US-35-01 — Verificar qualidade para análise

**Como/quero/para:** Como gestor, quero saber a confiabilidade dos dados antes de decidir.
**Sprint:** S09
**Etapa:** F05
**Prioridade:** P0
**Pontos:** 5
**Dependências:** Nenhuma story interna; observar dependências de capacidades da spec.

**Critérios de aceitação:**

1. **Dado** séries com fonte e escopo compatíveis, **quando** a análise iniciar, **então** a cobertura e atualização serem registradas.
2. **Dado** moedas ou denominadores incompatíveis, **quando** a comparação for solicitada, **então** o agente impedir a síntese indevida.

**Tarefas:** Validar escopo; checar qualidade; classificar ausente/zero/não calculável.
**Evidência de entrega:** Relatório de qualidade com incompatibilidade bloqueada.

### US-35-02 — Estabelecer linha de base

**Como/quero/para:** Como Orquestrador, quero referência anterior para avaliar a intervenção.
**Sprint:** S10
**Etapa:** F05
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-35-01

**Critérios de aceitação:**

1. **Dado** histórico suficiente no período escolhido, **quando** a linha de base for criada, **então** filtros, métricas e eventos relevantes ficarem fixados.
2. **Dado** histórico insuficiente, **quando** a base for solicitada, **então** a limitação e alternativa de observação serem apresentadas.

**Tarefas:** Selecionar período; versionar snapshot; vincular ações e rupturas.
**Evidência de entrega:** Linha de base reproduzível e caso de histórico insuficiente.

### US-35-03 — Avaliar mudanças e interferências

**Como/quero/para:** Como gestor, quero interpretação cuidadosa para não escalar uma conclusão frágil.
**Sprint:** S11
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-35-02

**Critérios de aceitação:**

1. **Dado** intervenção e dados comparáveis, **quando** o resultado for avaliado, **então** efeito observado e interferências serem separados.
2. **Dado** várias mudanças simultâneas, **quando** o agente explicar causalidade, **então** não atribuir efeito exclusivo sem suporte.

**Tarefas:** Comparar períodos; detectar eventos; classificar confiança e limitações.
**Evidência de entrega:** Avaliação com preço, estoque e conteúdo como fatores separados.

### US-35-04 — Entregar síntese e próximo passo

**Como/quero/para:** Como gestor, quero uma conclusão acionável para coordenar a operação.
**Sprint:** S11
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-35-03

**Critérios de aceitação:**

1. **Dado** análise sustentada por dados, **quando** a síntese for emitida, **então** fontes, método e recomendação serem consultáveis.
2. **Dado** resultado inconclusivo, **quando** o relatório encerrar, **então** indicar por quê e qual dado/teste falta.

**Tarefas:** Gerar resumo estruturado; vincular evidências; registrar aprendizado.
**Evidência de entrega:** Relatório suportado e relatório inconclusivo sem número inventado.

## 8. Definition of Done

- Requisitos RF-35-01 a RF-35-04 demonstrados nos cenários das stories.
- Contrato versionado, campos obrigatórios validados e evidências vinculadas ao contexto autorizado.
- Caminho positivo e falhas do domínio exercitados com dados de teste identificados.
- Nenhuma execução externa ocorre por decisão textual do agente; ações usam autorização e reconciliação aplicáveis.
- Limitações, custos observáveis e pendências documentados; resultados desconhecidos permanecem explícitos.
- Revisão funcional do responsável e integração com as capacidades dependentes demonstradas antes da liberação.

