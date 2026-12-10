# SPEC-33 — Agente de Finanças e Precificação

**Status:** 🟡 PLANEJADO — proposta para implementação, sem validação da conta.  
**Versão:** 1.0 · **Data:** 2026-12-08 · **Responsável funcional:** Responsável financeiro
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 7.8, 24, 27 e 33.
**Dependências de capacidades:** SPEC-25, SPEC-26, SPEC-05. As dependências devem estar disponíveis antes da integração; atividades no mesmo sprint seguem essa ordem.
**Sprints:** S16. Capacidade de referência de 40 pontos, sujeita a calibração.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo, escopo e limites

Construir economia rastreável por produto/oferta e estabelecer limites de preço, desconto e aquisição sem ocultar custos faltantes.

**Inclui:** custos variáveis, contribuição, cenários, ponto de equilíbrio publicitário condicionado e limites comerciais.

**Não inclui:** contabilidade completa, cálculo tributário presumido, lucro líquido sem modelo completo e alteração automática de preço.

**Premissas a validar:** custos e tratamento de impostos/devoluções precisam de validação da empresa; moeda e período devem ser compatíveis.

## 2. Requisitos e elementos

- **RF-33-01:** Versionar componentes de custo, origem, vigência, moeda e método de alocação.
- **RF-33-02:** Classificar margem como estimada ou apurada e informar custos incluídos/ausentes.
- **RF-33-03:** Calcular cenários e limites com fórmulas explícitas e sem misturar escopos incompatíveis.
- **RF-33-04:** Encaminhar limites aprovados à autorização; gasto de IA é separado de Ads e contribuição comercial.

| Elemento | Responsabilidade |
|---|---|
| E-33-01 — Ficha econômica | mantém receita, custos e hipóteses por versão. |
| E-33-02 — Simulador | compara preço, promoção, personalização e aquisição. |
| E-33-03 — Limites comerciais | propõe faixas e tetos validados pelo gestor. |

## 3. Entradas, saídas e contrato interno proposto

Recebe preço/receita, custos fornecidos, taxas aplicáveis, logística, personalização, devoluções e dados de Ads compatíveis.

Contrato lógico interno, independente de endpoints externos. Identificadores são referências, não credenciais. Campos opcionais ausentes devem ser identificados; valores desconhecidos não são inventados.

```json
{
  "product_id": "id",
  "offer_id": "id",
  "currency": "BRL ou contexto",
  "cost_version": "id",
  "components": [
    {
      "type": "production",
      "value": null,
      "basis": "unit|period|ratio",
      "source_ref": "id",
      "effective_at": "ISO-8601"
    }
  ],
  "margin": {
    "type": "estimated|measured",
    "value": null,
    "missing_components": []
  },
  "proposed_limits": {
    "min_price": null,
    "max_ad_spend": null,
    "assumptions": []
  }
}
```

Entrega ficha econômica, cenários e proposta de limites. Aprovação do responsável torna os limites utilizáveis pela camada de autorização.

## 4. Fluxo, estados e regras

Dados coletados → unidades/escopos validados → cálculo → cenários → validação humana → limite vigente → reavaliação após mudança.

- Custo desconhecido não equivale a zero.
- Receita e gasto atribuído precisam compartilhar escopo na fórmula usada.
- ACoS de equilíbrio depende da contribuição antes de Ads e hipóteses compatíveis.
- Mudança relevante de custo exige nova versão e revisão de limites afetados.

## 5. Ferramentas, perguntas e handoffs

**Permitido:** ler custos autorizados, calcular fórmulas, preparar cenários e perguntar lacunas.

**Proibido:** inventar tributo/taxa, declarar lucro líquido com custos parciais ou conceder orçamento.

**Perguntas quando faltarem dados:** quais custos entram, qual tratamento de devoluções, qual moeda, qual margem mínima e quem valida os números?

**Encaminhamento e conflito:** Logística fornece custo/capacidade; Custom adiciona produção; Ads recebe limites aprovados. Preço competitivo abaixo da margem exige decisão explícita.

**Conclusão do domínio:** modelo reproduzível com hipóteses e limites validados ou bloqueio claro por dados faltantes.

## 6. Falhas, requisitos não funcionais e validação

Moedas divergentes exigem conversão documentada ou separação; denominador zero gera não calculável; custo vencido gera revalidação.

Usar precisão monetária adequada e arredondamento explícito; preservar versões de cálculo e evitar exposição financeira a leitores sem acesso.

**Avaliação positiva:** custos completos geram contribuição e cenário reproduzíveis.

**Avaliação negativa:** taxa ausente deixa margem estimada e não libera teto automático como se fosse definitivo.

## 7. Stories e planejamento por sprint

### US-33-01 — Montar ficha econômica versionada

**Como/quero/para:** Como financeiro, quero custos rastreáveis para calcular contribuição.
**Sprint:** S16
**Etapa:** F08
**Prioridade:** P1
**Pontos:** 5
**Dependências:** Nenhuma story interna; observar dependências de capacidades da spec.

**Critérios de aceitação:**

1. **Dado** custos com unidade, moeda e origem, **quando** a ficha for criada, **então** cada componente ter vigência e método.
2. **Dado** custo desconhecido, **quando** a ficha calcular, **então** o item permanecer ausente, não zero.

**Tarefas:** Modelar componentes; validar unidades; versionar fonte e vigência.
**Evidência de entrega:** Ficha completa e ficha parcial com avisos.

### US-33-02 — Calcular contribuição e indicadores

**Como/quero/para:** Como gestor, quero distinguir estimativa e apuração para decidir com confiança.
**Sprint:** S16
**Etapa:** F08
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-33-01

**Critérios de aceitação:**

1. **Dado** receita e custos compatíveis, **quando** o cálculo executar, **então** fórmula e componentes explicarem o resultado.
2. **Dado** receita zero ou moedas incompatíveis, **quando** uma razão for solicitada, **então** o valor ser não calculável até tratar o contexto.

**Tarefas:** Implementar fórmulas; arredondamento; estados de qualidade.
**Evidência de entrega:** Casos numéricos reproduzíveis, incluindo divisão por zero.

### US-33-03 — Simular preço, desconto e aquisição

**Como/quero/para:** Como gestor, quero comparar cenários para escolher uma estratégia viável.
**Sprint:** S16
**Etapa:** F08
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-33-02

**Critérios de aceitação:**

1. **Dado** ficha vigente e hipóteses explícitas, **quando** desconto ou gasto mudar, **então** a contribuição projetada e limites aparecerem.
2. **Dado** cenário sem custo de personalização relevante, **quando** a viabilidade for avaliada, **então** a conclusão definitiva ser bloqueada.

**Tarefas:** Criar cenário isolado; calcular sensibilidade; identificar custos faltantes.
**Evidência de entrega:** Comparação de cenários com proteção de margem.

### US-33-04 — Propor e revisar limites comerciais

**Como/quero/para:** Como aprovador, quero limites versionados para controlar decisões de preço e Ads.
**Sprint:** S16
**Etapa:** F08
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-33-03

**Critérios de aceitação:**

1. **Dado** limite aprovado com vigência, **quando** o motor consultar a política, **então** usar apenas a versão autorizada.
2. **Dado** custo alterado materialmente, **quando** o limite anterior for reutilizado, **então** ser exigida reavaliação conforme sua validade.

**Tarefas:** Gerar proposta de limite; vincular aprovação; marcar reavaliação de custos.
**Evidência de entrega:** Limite aprovado e cenário de custo alterado sinalizado.

## 8. Definition of Done

- Requisitos RF-33-01 a RF-33-04 demonstrados nos cenários das stories.
- Contrato versionado, campos obrigatórios validados e evidências vinculadas ao contexto autorizado.
- Caminho positivo e falhas do domínio exercitados com dados de teste identificados.
- Nenhuma execução externa ocorre por decisão textual do agente; ações usam autorização e reconciliação aplicáveis.
- Limitações, custos observáveis e pendências documentados; resultados desconhecidos permanecem explícitos.
- Revisão funcional do responsável e integração com as capacidades dependentes demonstradas antes da liberação.

