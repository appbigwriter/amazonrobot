# SPEC-07 — Autorização, aprovações e limites agregados

**Status:** 🟡 PLANEJADO — especificação para implementação futura.  
**Versão:** 1.0 · **Data:** 8 de dezembro de 2026.  
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 4, 23, 24 e 33.  
**Dependências de capacidade:** SPEC-01, SPEC-02 e SPEC-06.  
**Responsável de produto:** gestor da operação; responsável técnico a designar.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## Objetivo e resultado esperado

Aplicar permissões e limites por lógica determinística antes de ações externas. Aprovação corresponde a uma versão concreta; regra persistente só dispensa revisão individual dentro de seu escopo. O texto produzido por agente não é autorização.

## Escopo e limites

Políticas, avaliação de ação, aprovação versionada, orçamento e revogação. Fora: interface completa da central de aprovações, autorização externa da Amazon e produção do modelo econômico.

Tecnologia, credenciais e limites numéricos não confirmados são premissas a validar. Os contratos abaixo são internos propostos, não endpoints oficiais da Amazon. Nenhuma conexão ou alteração externa foi realizada na elaboração desta spec.

## Elementos e requisitos funcionais

| Elemento | Nome | Comportamento |
|---|---|---|
| E-07-01 | Política persistente | Ator, ação, objetos, contexto, campos, faixas, validade e pré-condições delimitam autorização. |
| E-07-02 | Aprovação versionada | Decisão com autor competente, revisão, condições e validade; mudança material exige avaliação. |
| E-07-03 | Reserva de orçamento | Reserva atômica antes do despacho; confirmação e reconciliação controlam gasto conhecido e exposição pendente. |

- **RF-07-01:** Negativa explícita e revogação prevalecem; ausência de regra válida exige revisão conforme classe da ação.
- **RF-07-02:** Leitura, preparação, aprovação e execução são capacidades distintas.
- **RF-07-03:** Limites agregados incluem ações paralelas e reservas em aberto.
- **RF-07-04:** Gasto incerto não libera reserva silenciosamente.
- **RF-07-05:** Regra interna não amplia permissão externa; IA e Ads possuem envelopes separados.
- **RF-07-06:** Exposição econômica sem limite validado impede ação onerosa.

## Contratos, entidades e estados

EvaluateAction recebe actor, context, action_type, target_ids, proposal_id, revision, payload_hash e economic_exposure. Retorna allowed, needs_approval ou denied com reason e policy_version. ReserveBudget recebe envelope, period, currency, amount e idempotency_key. Approval referencia proposta imutável; BudgetEntry preserva reserva, confirmação, ajuste e liberação.

Comandos devem carregar correlação, contexto autorizado e versão quando houver alteração concorrente. Respostas separam resultado, avisos e impedimentos. Datas de observação, envio e confirmação são distintas; a UI não pode inferir sucesso externo a partir de um resultado local.

## Erros e requisitos não funcionais

APPROVAL_STALE exige revisão. BUDGET_EXCEEDED retém execução. POLICY_REVOKED impede despacho. EXPOSURE_UNKNOWN exige validação. CURRENCY_MISMATCH impede reserva incompatível.

Avaliação deve ser reproduzível pela versão da política e dados usados. Reservas e liberações são transacionais e idempotentes. A prévia exibida na UI não dispensa revalidar no despacho. Simulações não podem criar efeito externo ou reserva consumível.

Reservas controlam a exposição das decisões do Team Amazon; não garantem um teto instantâneo de gasto em plataformas com cobrança e relatórios defasados. Guardar orçamento configurado, gasto observado, exposição estimada, reservas e margem de segurança separadamente. Limites de contenção e frescor máximo precisam de validação; sem informação suficiente, impedir aumentos e sinalizar a incerteza. Pausar não estorna gasto consumado.

**Orçamento contínuo:** campanhas ativas geram exposição após a ação de configuração. O contrato `ContinuousBudgetPolicy` registra escopo, período, moeda, teto operacional, limites nativos verificados, cadência de leitura, defasagem máxima aceita, exposição pendente estimada, margem conservadora e ação de contenção autorizada. A reconciliação deve atualizar esse envelope enquanto houver campanha ativa, não apenas ao criar a campanha. Ao perder visibilidade além da tolerância, impedir aumentos e solicitar/executar a contenção aprovada, incluindo pausa de campanhas se coberta. Um teto absoluto de cobrança só pode ser declarado se a fonte efetivamente o garantir; nos demais casos apresentar a tolerância operacional acordada e o risco residual.

## Stories e alocação de sprint

Pontos são estimativas relativas preliminares, sem equivalência com horas ou compromisso de prazo. Dependências de capacidade precisam estar disponíveis antes do aceite da story, exceto spikes independentes. Dentro da mesma sprint, ordenar dependências antes de consumidoras.

### US-07-01 — Configurar e simular autonomia

**Sprint:** S06
**Etapa:** F04
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** Nenhuma.

Como gestor, quero definir e simular ações permitidas para delegar com clareza.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dada regra de lance para campanhas específicas, quando simular ação dentro da faixa, então retorna permitida e regra usada.
- **Dado/Quando/Então — falha ou limite:** Dada campanha fora do escopo ou regra expirada, quando simular, então retorna revisão ou negativa sem ampliar a regra.

**Tarefas técnicas:** Modelar políticas; criar avaliador determinístico; definir precedência; simular sem efeito.

**Evidência de entrega:** Matriz de decisões permitidas, negadas e dependentes de aprovação.

### US-07-02 — Vincular aprovação à revisão

**Sprint:** S06
**Etapa:** F04
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-07-01.

Como aprovador, quero autorizar o antes/depois exato para impedir alterações não revisadas.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dada proposta v2 aprovada, quando avaliar payload de mesmo hash/revisão, então reconhece autorização aplicável.
- **Dado/Quando/Então — falha ou limite:** Dada v3 com custo ou escopo alterado, quando tentar aprovação v2, então marca desatualizada e exige avaliação.

**Tarefas técnicas:** Persistir decisão imutável; calcular hash; conferir validade e competência do aprovador.

**Evidência de entrega:** Versão aprovada admitida e mudança material bloqueada.

### US-07-03 — Reservar orçamento sob concorrência

**Sprint:** S06
**Etapa:** F04
**Prioridade:** P0  
**Pontos:** 8  
**Dependências:** US-07-01, US-07-02.

Como financeiro, quero reservar limites entre ações paralelas para evitar gasto acima do autorizado.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado saldo para apenas uma de duas ações simultâneas, quando reservar, então admite só uma e retém a outra.
- **Dado/Quando/Então — falha ou limite:** Dada resposta externa desconhecida, quando reconciliar, então não libera reserva como se o gasto fosse zero.
- **Dado/Quando/Então — defasagem:** Dado gasto externo atrasado além da tolerância aprovada, quando avaliar aumento de exposição, então retém o aumento e apresenta último gasto observado, exposição estimada e contenção autorizada.

**Tarefas técnicas:** Implementar ledger atômico; mapear exposição por ação e campanha contínua; separar envelopes; configurar monitor de frescor e contenção; testar corrida e idempotência.

**Evidência de entrega:** Roteiro concorrente com saldo/reservas consistentes e resposta desconhecida.

### US-07-04 — Revogar regra e revalidar despacho

**Sprint:** S06
**Etapa:** F04
**Prioridade:** P0  
**Pontos:** 3  
**Dependências:** US-07-01, US-07-02, US-07-03.

Como gestor, quero revogar autorização persistente para impedir novas ações dependentes dela.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dada regra revogada antes do despacho, quando trabalhador conferir, então retém e informa razão.
- **Dado/Quando/Então — falha ou limite:** Dada ação já enviada, quando revogar, então mantém reconciliação sem afirmar cancelamento externo.

**Tarefas técnicas:** Versionar revogação; revalidar ator/política/orçamento; auditar motivo e decisão.

**Evidência de entrega:** Histórico de prévia permitida seguida de despacho negado por revogação.

## Validação e Definition of Done

- Demonstrar sucesso e falha de cada story com dados de teste identificados.
- Conferir isolamento, permissões e ausência de exposição indevida nos contratos afetados.
- Verificar requisitos funcionais e vincular evidências às stories.
- Documentar configuração, limites, erros e dependências ainda não habilitadas.
- Não substituir pendência externa por dado fictício ou declaração de sucesso.
- Aceitar cada incremento somente após seus critérios; stories de releases futuras permanecem planejadas.
