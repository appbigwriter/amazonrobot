# SPEC-34 — Agente de Amazon Ads e Aquisição

**Status:** 🟡 PLANEJADO — proposta para implementação, sem validação da conta.  
**Versão:** 1.0 · **Data:** 2026-12-08 · **Responsável funcional:** Gestor de publicidade
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 7.9, 12.4, 14.2, 23, 24 e 27.
**Dependências de capacidades:** SPEC-25, SPEC-26, SPEC-28, SPEC-30, SPEC-32, SPEC-33, SPEC-35, SPEC-07, SPEC-08. As dependências devem estar disponíveis antes da integração; atividades no mesmo sprint seguem essa ordem.
**Sprints:** S20. Capacidade de referência de 40 pontos, sujeita a calibração.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo, escopo e limites

Preparar e otimizar aquisição paga com produtos aptos, capacidade e limites econômicos aprovados, distinguindo configuração, entrega e resultado.

**Inclui:** elegibilidade, campanhas, segmentação, lances, orçamento, termos, testes e recomendações de continuidade.

**Não inclui:** garantia de vendas, orçamento implícito, alteração irrestrita e tratamento de Ads como correção de todo problema de catálogo.

**Premissas a validar:** cobertura de integração e elegibilidade serão validadas por marketplace; atribuição e maturação dependem da fonte efetiva.

## 2. Requisitos e elementos

- **RF-34-01:** Bloquear lançamento sem aptidão, elegibilidade, capacidade e limite econômico confirmados no escopo necessário.
- **RF-34-02:** Preparar campanha com objetivo, produtos, segmentação, lances, orçamento e critérios de avaliação.
- **RF-34-03:** Respeitar limites agregados e autorizações persistentes; mudanças materiais fora do limite exigem aprovação.
- **RF-34-04:** Avaliar entrega e desempenho conforme atribuição, maturação, qualidade dos dados e contribuição estimada.

| Elemento | Responsabilidade |
|---|---|
| E-34-01 — Gate de prontidão | confere catálogo, oferta, capacidade e finanças. |
| E-34-02 — Planejador de campanha | prepara estrutura, hipótese, lances e orçamento. |
| E-34-03 — Otimizador supervisionado | propõe ajustes e verifica limites antes de executar. |

## 3. Entradas, saídas e contrato interno proposto

Recebe produtos e conteúdo, evidências de elegibilidade, limites aprovados, métricas e capacidade. Cada número tem período, moeda e atribuição.

Contrato lógico interno, independente de endpoints externos. Identificadores são referências, não credenciais. Campos opcionais ausentes devem ser identificados; valores desconhecidos não são inventados.

```json
{
  "campaign_plan_id": "id",
  "account_id": "id",
  "marketplace_id": "id",
  "product_ids": [],
  "readiness": {
    "catalog": {"status": "pass|pending|fail", "evidence_refs": [], "checked_at": "instante", "valid_until": "instante", "source_version": "referência"},
    "offer": {"status": "pass|pending|fail", "evidence_refs": [], "checked_at": "instante", "valid_until": "instante", "source_version": "referência"},
    "eligibility": {"status": "pass|pending|fail", "evidence_refs": [], "checked_at": "instante", "valid_until": "instante", "source_version": "referência"},
    "capacity": {"status": "pass|pending|fail", "evidence_refs": [], "checked_at": "instante", "valid_until": "instante", "source_version": "referência"},
    "finance": {"status": "pass|pending|fail", "evidence_refs": [], "checked_at": "instante", "valid_until": "instante", "source_version": "referência"}
  },
  "targeting": [],
  "budget": {
    "amount": null,
    "currency": "contexto",
    "period": "texto",
    "policy_ref": "id"
  },
  "evaluation": {
    "window": "definir",
    "attribution": "fonte",
    "stop_rules": []
  },
  "proposed_changes": []
}
```

Entrega proposta de campanha ou ajuste com plano de verificação. Apenas a camada de execução aplica mudanças autorizadas.

Todos os gates precisam de `pass` válido no escopo e instante do despacho. O contrato contínuo de orçamento da SPEC-07 acompanha gasto/exposição durante a campanha; reservar uma ação de configuração não encerra esse monitoramento.

## 4. Fluxo, estados e regras

Prontidão → proposta → autorização → execução → conferência de configuração/entrega → maturação → avaliação → manter/ajustar/interromper.

- Produto sem elegibilidade confirmada não é marcado pronto.
- Orçamento de várias campanhas deve respeitar o teto agregado.
- Dados recentes sujeitos a atribuição não justificam conclusão definitiva prematura.
- Ajustes dentro de regra persistente não exigem aprovação repetida; fora dela geram proposta.
- Gasto já realizado não é reversível por pausar campanha.
- Reservas internas não garantem teto instantâneo de cobrança externa. Exibir defasagem, orçamento configurado, gasto observado, exposição estimada e margem de segurança; dados fora da tolerância impedem novos aumentos e acionam contenção autorizada.

## 5. Ferramentas, perguntas e handoffs

**Permitido:** ler campanhas e relatórios autorizados; preparar planos; solicitar ajustes via política e executor.

**Proibido:** aumentar teto por conta própria, executar por texto livre, simular atribuição ou ignorar restrição operacional.

**Perguntas quando faltarem dados:** qual objetivo, verba total, perda tolerável e horizonte? Quais produtos estão prontos? Qual margem e capacidade foram validadas?

**Encaminhamento e conflito:** Catálogo/Conteúdo corrigem prontidão; Finanças define limites; Logística limita expansão; Inteligência avalia resultado. Conflitos de escala são escalonados ao Orquestrador.

**Conclusão do domínio:** campanha/ajuste aplicado e verificado; avaliação só conclui com dados suficientes ou resultado explicitamente inconclusivo.

## 6. Falhas, requisitos não funcionais e validação

Sem impressões pode indicar vários fatores; diagnóstico preserva hipóteses. Métrica ausente não vira zero; resposta externa desconhecida segue reconciliação sem nova criação cega.

Auditar valores antes/depois e política usada; contabilizar reservas concorrentes; proteger credenciais; simulação não gasta verba real.

**Avaliação positiva:** plano elegível e aprovado entra em execução com orçamento e critérios claros.

**Avaliação negativa:** aumento simultâneo de campanhas além do teto é recusado apesar de cada incremento individual parecer permitido.

## 7. Stories e planejamento por sprint

### US-34-01 — Avaliar prontidão para aquisição

**Como/quero/para:** Como gestor, quero conferir pré-condições para investir em produtos aptos.
**Sprint:** S20
**Etapa:** F12
**Prioridade:** P1
**Pontos:** 5
**Dependências:** Nenhuma story interna; observar dependências de capacidades da spec.

**Critérios de aceitação:**

1. **Dado** produto com evidências de aptidão, margem e capacidade, **quando** o gate executar, **então** a prontidão registrar origem e validade.
2. **Dado** elegibilidade ou custo essencial desconhecido, **quando** o lançamento for solicitado, **então** o plano ficar pendente sem iniciar gasto.
3. **Dado** prontidão anteriormente aprovada e estoque, capacidade ou elegibilidade alterados, **quando** a pré-condição for reconferida no despacho, **então** invalidar o gate afetado e reter envio até nova validação.

**Tarefas:** Integrar gates; definir validade; emitir diagnóstico de bloqueios.
**Evidência de entrega:** Checklist de produto apto e produto bloqueado.

### US-34-02 — Preparar campanha revisável

**Como/quero/para:** Como aprovador, quero plano concreto para autorizar orçamento e segmentação.
**Sprint:** S20
**Etapa:** F12
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-34-01

**Critérios de aceitação:**

1. **Dado** prontidão confirmada e objetivo definido, **quando** o plano for preparado, **então** produtos, segmentações, lances, orçamento e critérios aparecerem.
2. **Dado** plano sem limite agregado, **quando** a revisão validar, **então** o envio ser impedido até completar a proposta.

**Tarefas:** Modelar estrutura; vincular hipóteses; produzir diff e plano de medição.
**Evidência de entrega:** Proposta completa com orçamento e critérios de interrupção.

### US-34-03 — Executar ajustes dentro de limites

**Como/quero/para:** Como gestor, quero otimização autorizada para reduzir trabalho repetitivo.
**Sprint:** S20
**Etapa:** F12
**Prioridade:** P1
**Pontos:** 8
**Dependências:** US-34-02

**Critérios de aceitação:**

1. **Dado** ajuste coberto por regra persistente e reserva disponível, **quando** a ação for solicitada, **então** o executor validar e registrar política sem nova aprovação manual.
2. **Dado** ajustes concorrentes excedendo o teto, **quando** a reserva ocorrer, **então** a ação excedente ser bloqueada antes do envio.
3. **Dado** relatório de gasto desatualizado além do limite aprovado, **quando** o otimizador avaliar expansão, **então** não aumentar exposição e registrar a contenção disponível, sem prometer reversão de consumo já ocorrido.

**Tarefas:** Integrar política/reservas; enviar via executor; verificar configuração.
**Evidência de entrega:** Ajuste autorizado e disputa de teto com uma ação negada.

### US-34-04 — Avaliar entrega e resultado

**Como/quero/para:** Como gestor, quero decidir continuidade com dados maduros para evitar desperdício.
**Sprint:** S20
**Etapa:** F12
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-34-03

**Critérios de aceitação:**

1. **Dado** janela e dados compatíveis suficientes, **quando** a avaliação executar, **então** manter, ajustar ou interromper ter justificativa econômica.
2. **Dado** poucos cliques ou atribuição ainda incompleta, **quando** a síntese ocorrer, **então** a conclusão ser inconclusiva ou condicionada.

**Tarefas:** Analisar entrega/termos; calcular indicadores; aplicar critérios e limitações.
**Evidência de entrega:** Relatório de campanha com decisão e caso inconclusivo.

## 8. Definition of Done

- Requisitos RF-34-01 a RF-34-04 demonstrados nos cenários das stories.
- Contrato versionado, campos obrigatórios validados e evidências vinculadas ao contexto autorizado.
- Caminho positivo e falhas do domínio exercitados com dados de teste identificados.
- Nenhuma execução externa ocorre por decisão textual do agente; ações usam autorização e reconciliação aplicáveis.
- Limitações, custos observáveis e pendências documentados; resultados desconhecidos permanecem explícitos.
- Revisão funcional do responsável e integração com as capacidades dependentes demonstradas antes da liberação.

