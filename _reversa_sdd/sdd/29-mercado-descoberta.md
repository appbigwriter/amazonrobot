# SPEC-29 — Agente de Mercado e Descoberta

**Status:** 🟡 PLANEJADO — proposta para implementação, sem validação da conta.  
**Versão:** 1.0 · **Data:** 2026-12-08 · **Responsável funcional:** Gestor comercial
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 7.4, 10, 13 e 21.
**Dependências de capacidades:** SPEC-25, SPEC-26, SPEC-28, SPEC-35. As dependências devem estar disponíveis antes da integração; atividades no mesmo sprint seguem essa ordem.
**Sprints:** S15. Capacidade de referência de 40 pontos, sujeita a calibração.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo, escopo e limites

Identificar linguagem, intenção e alternativas do comprador para orientar posicionamento e descoberta com fontes explícitas.

**Inclui:** pesquisa de termos, comparação de apresentação/oferta e oportunidades para Conteúdo e Ads.

**Não inclui:** garantia de ranking, volume de busca sem fonte, cópia de concorrentes e inferência de algoritmo interno.

**Premissas a validar:** ferramentas de pesquisa, relatórios e cobertura de dados serão validados; observação manual pode ser parcial e contextual.

## 2. Requisitos e elementos

- **RF-29-01:** Agrupar termos por intenção, aplicação, ocasião e atributo comprovado do produto.
- **RF-29-02:** Comparar concorrentes em critérios documentados, com marketplace, data e condição observada.
- **RF-29-03:** Distinguir volume medido, estimativa e ausência de informação; não usar posição isolada como prova global.
- **RF-29-04:** Priorizar oportunidades por relevância, evidência e dependências e encaminhá-las a Conteúdo/Ads.

| Elemento | Responsabilidade |
|---|---|
| E-29-01 — Mapa de intenções | liga termos a necessidades e atributos reais. |
| E-29-02 — Quadro competitivo | compara apresentação, preço e oferta no contexto observado. |
| E-29-03 — Fila de oportunidades | classifica hipótese e próximo teste. |

## 3. Entradas, saídas e contrato interno proposto

Recebe ficha validada, categoria, público, métricas disponíveis, relatórios de termos e observações de mercado autorizadas.

Contrato lógico interno, independente de endpoints externos. Identificadores são referências, não credenciais. Campos opcionais ausentes devem ser identificados; valores desconhecidos não são inventados.

```json
{
  "product_id": "id",
  "marketplace_id": "id",
  "research_at": "ISO-8601",
  "intents": [
    {
      "need": "texto",
      "terms": [],
      "supported_attributes": [],
      "evidence_refs": []
    }
  ],
  "competitors": [
    {
      "reference": "id/url",
      "observed_at": "ISO-8601",
      "comparisons": []
    }
  ],
  "opportunities": [
    {
      "hypothesis": "texto",
      "confidence": "supported|tentative",
      "next_owner": "content|ads",
      "missing_data": []
    }
  ]
}
```

Entrega mapa de intenções e briefing de posicionamento; números sem fonte permanecem ausentes e oportunidades são hipóteses de melhoria.

## 4. Fluxo, estados e regras

Produto contextualizado → fontes avaliadas → intenções agrupadas → comparação → oportunidades priorizadas → handoff.

- Separar consultas de marca e genéricas quando a fonte permitir.
- Termo relevante deve corresponder à oferta real.
- Não extrapolar local, dispositivo ou horário observado para todo o marketplace.
- Registrar diferenças de frete/personalização ao comparar preços.

## 5. Ferramentas, perguntas e handoffs

**Permitido:** leitura de fontes autorizadas, métricas, ficha e evidências; criação de pesquisa e briefings.

**Proibido:** inventar volume, raspar fonte sem capacidade aprovada, copiar ativos ou prometer posição.

**Perguntas quando faltarem dados:** quem compra, para qual uso, em que ocasião e com quais diferenciais comprovados? Quais termos já geram pedidos?

**Encaminhamento e conflito:** Conteúdo recebe intenções e atributos; Ads recebe hipóteses de segmentação após seus gates. Conflito entre termo popular e produto real é resolvido em favor da fidelidade.

**Conclusão do domínio:** oportunidades úteis com fontes e próxima ação, inclusive parecer de dados insuficientes.

## 6. Falhas, requisitos não funcionais e validação

Fonte indisponível reduz cobertura; dados concorrentes inconsistentes preservam ambos com condição; amostra pequena exige ressalva.

Deduplicar termos sem apagar diferenças semânticas; registrar período e origem; pesquisa deve respeitar isolamento e limite de custo.

**Avaliação positiva:** termos de uso comprovado produzem briefing com intenção e fonte.

**Avaliação negativa:** uma busca sem encontrar o item não gera diagnóstico confirmado de desindexação.

## 7. Stories e planejamento por sprint

### US-29-01 — Construir mapa de intenções

**Como/quero/para:** Como gestor, quero entender a linguagem do comprador para orientar o posicionamento.
**Sprint:** S15
**Etapa:** F08
**Prioridade:** P1
**Pontos:** 5
**Dependências:** Nenhuma story interna; observar dependências de capacidades da spec.

**Critérios de aceitação:**

1. **Dado** ficha validada e termos com fonte, **quando** a pesquisa agrupar consultas, **então** cada grupo ligar necessidade e atributo real.
2. **Dado** termo popular incompatível com o produto, **quando** o mapa for validado, **então** o termo ser excluído com justificativa.

**Tarefas:** Normalizar termos; classificar intenção; relacionar atributos e fonte.
**Evidência de entrega:** Mapa de intenções com exclusão fundamentada.

### US-29-02 — Comparar alternativas de mercado

**Como/quero/para:** Como gestor comercial, quero comparação contextual para identificar diferenças relevantes.
**Sprint:** S15
**Etapa:** F08
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-29-01

**Critérios de aceitação:**

1. **Dado** ofertas comparáveis observadas, **quando** a comparação executar, **então** preço, frete, personalização e data serem identificados.
2. **Dado** preço sem condição de frete, **quando** a alternativa ser comparada, **então** a limitação impedir conclusão absoluta de competitividade.

**Tarefas:** Definir amostra; coletar observações autorizadas; comparar critérios.
**Evidência de entrega:** Quadro competitivo com cobertura e ressalvas.

### US-29-03 — Priorizar oportunidades

**Como/quero/para:** Como Orquestrador, quero hipóteses priorizadas para direcionar o trabalho dos agentes.
**Sprint:** S15
**Etapa:** F08
**Prioridade:** P1
**Pontos:** 3
**Dependências:** US-29-02

**Critérios de aceitação:**

1. **Dado** lacuna sustentada por pesquisa, **quando** o agente priorizar, **então** benefício esperado, dependências e próximo responsável aparecerem.
2. **Dado** volume de busca sem fonte, **quando** a oportunidade for pontuada, **então** o número não ser usado como fato.

**Tarefas:** Classificar evidência; definir critérios de prioridade; produzir backlog.
**Evidência de entrega:** Oportunidades com critérios e dados ausentes explícitos.

### US-29-04 — Entregar briefing e avaliar uso

**Como/quero/para:** Como responsável por conteúdo, quero um briefing rastreável para produzir texto fiel.
**Sprint:** S15
**Etapa:** F08
**Prioridade:** P1
**Pontos:** 3
**Dependências:** US-29-03

**Critérios de aceitação:**

1. **Dado** pesquisa concluída, **quando** o handoff ocorrer, **então** intenções, termos e limites acompanharem o briefing.
2. **Dado** fonte ficar desatualizada antes do uso, **quando** o conteúdo depender dela, **então** ser sinalizada necessidade de revalidação.

**Tarefas:** Versionar briefing; vincular destino; registrar feedback e validade.
**Evidência de entrega:** Briefing consumível e aviso de revalidação.

## 8. Definition of Done

- Requisitos RF-29-01 a RF-29-04 demonstrados nos cenários das stories.
- Contrato versionado, campos obrigatórios validados e evidências vinculadas ao contexto autorizado.
- Caminho positivo e falhas do domínio exercitados com dados de teste identificados.
- Nenhuma execução externa ocorre por decisão textual do agente; ações usam autorização e reconciliação aplicáveis.
- Limitações, custos observáveis e pendências documentados; resultados desconhecidos permanecem explícitos.
- Revisão funcional do responsável e integração com as capacidades dependentes demonstradas antes da liberação.

