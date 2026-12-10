# SPEC-32 — Agente de Oferta, Estoque e Logística

**Status:** 🟡 PLANEJADO — proposta para implementação, sem validação da conta.  
**Versão:** 1.0 · **Data:** 2026-12-08 · **Responsável funcional:** Responsável operacional
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 7.7, 10, 14 e 20.
**Dependências de capacidades:** SPEC-25, SPEC-26, SPEC-28. As dependências devem estar disponíveis antes da integração; atividades no mesmo sprint seguem essa ordem.
**Sprints:** S15, S16. Capacidade de referência de 40 pontos, sujeita a calibração.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo, escopo e limites

Avaliar se a oferta é comprável, competitiva e atendível pelo negócio, identificando limitações antes da ampliação da demanda.

**Inclui:** disponibilidade, estoque, cobertura, prazo, produção, expedição, capacidade e alternativas de atendimento.

**Não inclui:** alterar estoque/preço sem autorização, garantir destaque da oferta ou prometer modalidade incompatível.

**Premissas a validar:** dados de capacidade podem ser fornecidos manualmente; cobertura e oferta observadas dependem da região e fonte.

## 2. Requisitos e elementos

- **RF-32-01:** Separar estoque observado, disponibilidade comercial e capacidade produtiva.
- **RF-32-02:** Avaliar frete, prazo e compra no contexto regional pretendido e data de observação.
- **RF-32-03:** Comparar alternativas logísticas por compatibilidade, custo informado e exigências verificadas.
- **RF-32-04:** Emitir limites operacionais para campanhas, promoções e personalização.

| Elemento | Responsabilidade |
|---|---|
| E-32-01 — Diagnóstico da oferta | mostra disponibilidade e condições observadas. |
| E-32-02 — Mapa de capacidade | confronta produção, estoque e demanda planejada. |
| E-32-03 — Comparador logístico | avalia alternativas condicionadas ao produto/programa. |

## 3. Entradas, saídas e contrato interno proposto

Recebe ofertas, estoque, prazos, regiões prioritárias, produção e calendário/capacidade informados; custos devem indicar origem.

Contrato lógico interno, independente de endpoints externos. Identificadores são referências, não credenciais. Campos opcionais ausentes devem ser identificados; valores desconhecidos não são inventados.

```json
{
  "offer_id": "id",
  "marketplace_id": "id",
  "observed_at": "ISO-8601",
  "availability": "available|unavailable|unknown",
  "delivery_context": {
    "region": "texto",
    "shipping_cost": null,
    "promise": null
  },
  "capacity": {
    "units_per_period": null,
    "period": "texto",
    "source_ref": "id"
  },
  "constraints": [],
  "alternatives": []
}
```

Entrega diagnóstico e plano de estoque/capacidade; recomendações de mudança são propostas com verificação prevista.

## 4. Fluxo, estados e regras

Oferta identificada → disponibilidade observada → cobertura/capacidade avaliadas → alternativas comparadas → limites encaminhados → verificação.

- Prazo deve considerar produção e expedição quando aplicável.
- Estoque igual a zero e dado de estoque desconhecido são estados distintos.
- Destaque observado não implica elegibilidade permanente.
- Aumento de demanda exige capacidade compatível ou plano de restrição.

## 5. Ferramentas, perguntas e handoffs

**Permitido:** consultar ofertas e dados operacionais autorizados; calcular cenários e preparar propostas.

**Proibido:** inventar cobertura, prazo ou capacidade; ativar logística ou alterar saldo por inferência.

**Perguntas quando faltarem dados:** qual região importa, qual estoque utilizável, quantas unidades podem ser produzidas e qual o tempo de expedição?

**Encaminhamento e conflito:** Finanças avalia custos; Custom define exigências de produção; Ads recebe teto operacional. Divergência entre prazo anunciado e real gera prioridade de correção.

**Conclusão do domínio:** condições verificadas no escopo e restrições explicitadas, com plano operacional aplicável.

## 6. Falhas, requisitos não funcionais e validação

Região sem consulta disponível gera cobertura desconhecida; fonte conflitante exige conferência; capacidade não validada bloqueia recomendação de escala.

Toda promessa observada tem contexto e data; cenários devem ser reproduzíveis e distinguir unidade/período.

**Avaliação positiva:** capacidade confirmada e demanda estimada produzem limite de expansão.

**Avaliação negativa:** ausência de informação de produção não é tratada como capacidade ilimitada.

## 7. Stories e planejamento por sprint

### US-32-01 — Diagnosticar compra e entrega

**Como/quero/para:** Como gestor, quero saber se a oferta atende às regiões pretendidas.
**Sprint:** S15
**Etapa:** F08
**Prioridade:** P1
**Pontos:** 5
**Dependências:** Nenhuma story interna; observar dependências de capacidades da spec.

**Critérios de aceitação:**

1. **Dado** oferta e contexto regional consultáveis, **quando** a análise executar, **então** disponibilidade, frete e prazo terem origem e data.
2. **Dado** região sem consulta suportada, **quando** o diagnóstico consolidar, **então** a cobertura permanecer desconhecida.

**Tarefas:** Normalizar oferta; registrar contexto de entrega; separar elegibilidade/destaque.
**Evidência de entrega:** Diagnóstico de duas regiões com cobertura distinta.

### US-32-02 — Mapear estoque e capacidade

**Como/quero/para:** Como responsável operacional, quero confrontar estoque e produção para evitar sobrecarga.
**Sprint:** S15
**Etapa:** F08
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-32-01

**Critérios de aceitação:**

1. **Dado** estoque e produção validados, **quando** um cenário de demanda for analisado, **então** limites e risco de ruptura aparecerem.
2. **Dado** capacidade sem período ou unidade, **quando** o dado for importado, **então** ser pedida correção sem cálculo ambíguo.

**Tarefas:** Criar modelo de capacidade; vincular fonte; calcular restrições.
**Evidência de entrega:** Cenário de demanda com restrição e dado inválido rejeitado.

### US-32-03 — Comparar alternativas logísticas

**Como/quero/para:** Como gestor, quero alternativas compatíveis para escolher atendimento.
**Sprint:** S16
**Etapa:** F08
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-32-02

**Critérios de aceitação:**

1. **Dado** custos e condições de duas alternativas, **quando** a comparação executar, **então** benefícios, requisitos e limitações serem explícitos.
2. **Dado** modalidade incompatível com personalização, **quando** a comparação validar regras, **então** a opção ser excluída ou condicionada.

**Tarefas:** Montar matriz; conferir compatibilidade; encaminhar custo a Finanças.
**Evidência de entrega:** Matriz de alternativas e justificativa de incompatibilidade.

### US-32-04 — Emitir limites e verificar melhorias

**Como/quero/para:** Como Orquestrador, quero limites operacionais para coordenar crescimento.
**Sprint:** S16
**Etapa:** F08
**Prioridade:** P1
**Pontos:** 3
**Dependências:** US-32-03

**Critérios de aceitação:**

1. **Dado** capacidade e oferta confirmadas, **quando** o parecer for emitido, **então** Ads e promoções receberem condições de expansão.
2. **Dado** prazo corrigido mas não confirmado externamente, **quando** o caso tentar encerrar, **então** continuar em verificação.

**Tarefas:** Publicar restrições; vincular propostas; conferir oferta após mudança.
**Evidência de entrega:** Parecer operacional e comparação antes/depois.

## 8. Definition of Done

- Requisitos RF-32-01 a RF-32-04 demonstrados nos cenários das stories.
- Contrato versionado, campos obrigatórios validados e evidências vinculadas ao contexto autorizado.
- Caminho positivo e falhas do domínio exercitados com dados de teste identificados.
- Nenhuma execução externa ocorre por decisão textual do agente; ações usam autorização e reconciliação aplicáveis.
- Limitações, custos observáveis e pendências documentados; resultados desconhecidos permanecem explícitos.
- Revisão funcional do responsável e integração com as capacidades dependentes demonstradas antes da liberação.

