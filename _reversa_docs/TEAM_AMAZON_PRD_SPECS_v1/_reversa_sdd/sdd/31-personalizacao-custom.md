# SPEC-31 — Agente de Personalização e Amazon Custom

**Status:** 🟡 PLANEJADO — proposta para implementação, sem validação da conta.  
**Versão:** 1.0 · **Data:** 2026-12-08 · **Responsável funcional:** Gestor de produção e operação
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 7.6, 12.5, 14.1 e 34.3.
**Dependências de capacidades:** SPEC-25, SPEC-26, SPEC-28, SPEC-30, SPEC-32, SPEC-33, SPEC-37. As dependências devem estar disponíveis antes da integração; atividades no mesmo sprint seguem essa ordem.
**Sprints:** S18. Capacidade de referência de 40 pontos, sujeita a calibração.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo, escopo e limites

Avaliar a adequação da personalização e preparar uma experiência de compra que gere especificação utilizável pela produção.

**Inclui:** parecer de adequação, regras, opções, instruções, precificação de personalização e roteiro de teste ponta a ponta.

**Não inclui:** pressupor disponibilidade do programa em qualquer marketplace ou recomendar Custom como solução genérica de exposição.

**Premissas a validar:** recursos e condições regionais serão verificados; a documentação de outro país é referência condicionada, não autorização local.

## 2. Requisitos e elementos

- **RF-31-01:** Distinguir variação comum, configuração de produto e entrada de personalização do comprador.
- **RF-31-02:** Verificar elegibilidade e compatibilidade operacional antes de propor implantação.
- **RF-31-03:** Definir opções, limites, combinações, preços adicionais e instruções sem exceder capacidade real.
- **RF-31-04:** Testar entendimento do comprador e transmissão da especificação à produção antes de considerar o fluxo validado.

| Elemento | Responsabilidade |
|---|---|
| E-31-01 — Parecer de adequação | separa necessidade, elegibilidade e viabilidade. |
| E-31-02 — Modelo de personalização | define entradas, opções e restrições. |
| E-31-03 — Teste operacional | confere captura, produção e prazo. |

## 3. Entradas, saídas e contrato interno proposto

Recebe ficha, necessidade do comprador, regras disponíveis, ativos, custos e capacidade. Exemplos de pedido devem ser dados de teste sem informação pessoal desnecessária.

Contrato lógico interno, independente de endpoints externos. Identificadores são referências, não credenciais. Campos opcionais ausentes devem ser identificados; valores desconhecidos não são inventados.

```json
{
  "product_id": "id",
  "account_id": "id",
  "marketplace_id": "id",
  "regional_availability": "available|unavailable|unknown",
  "product_suitability": "suitable|conditional|unsuitable|unknown",
  "eligibility": {
    "status": "confirmed|pending|not_eligible|unknown",
    "checked_at": "instante",
    "valid_until": "instante",
    "evidence_refs": [],
    "rule_refs": []
  },
  "inputs": [
    {
      "kind": "text|image|option",
      "label": "texto",
      "required": true,
      "constraints": {}
    }
  ],
  "pricing_rules": [],
  "production_spec": {
    "fields": [],
    "handoff": "processo"
  },
  "validation": {
    "buyer_flow": "pending",
    "production_flow": "pending"
  }
}
```

Entrega parecer, modelo e plano de implantação/teste; adesão ou alteração externa segue proposta autorizada.

Disponibilidade regional, elegibilidade da conta e adequação do produto são dimensões independentes. Recurso existente na região não confirma acesso da conta nem viabilidade operacional. Esses estados devem ser preservados na página SPEC-17 e na matriz SPEC-38.

## 4. Fluxo, estados e regras

Necessidade identificada → condições verificadas → modelo desenhado → capacidade/custos validados → fluxo testado → proposta ou parecer de não adequação.

- Não codificar limites de Custom como universais sem fonte regional.
- Pedido de personalização deve ser inequívoco para a produção.
- Opção impossível ou sem custo conhecido fica bloqueada.
- Compatibilidade logística deve ser verificada com as condições do programa aplicável.

## 5. Ferramentas, perguntas e handoffs

**Permitido:** consultar documentação autorizada, ficha e custos; preparar modelo e testes; simular entradas em ambiente controlado.

**Proibido:** aderir a programa sem autorização, prometer recursos não confirmados ou coletar imagens/dados de cliente sem necessidade.

**Perguntas quando faltarem dados:** o comprador precisa digitar, enviar arquivo ou escolher opções? Quais combinações são fabricáveis? Quem confere a especificação e em quanto tempo?

**Encaminhamento e conflito:** Logística valida prazo/capacidade; Finanças valida adicionais; Conteúdo explica opções; Programas verifica adesão. Se a personalização inviabiliza a logística planejada, apresentar alternativa ao gestor.

**Conclusão do domínio:** parecer completo e, quando implantado, fluxo validado até especificação de produção; disponibilidade comercial não pode ser inferida da simulação.

## 6. Falhas, requisitos não funcionais e validação

Entrada incompatível produz mensagem específica; regra regional ausente impede recomendação definitiva; falha de transmissão impede marcar fluxo como pronto.

Versionar regras e exemplos de pedido; minimizar dados de comprador; manter correspondência exata entre opção exibida, preço e especificação.

**Avaliação positiva:** texto permitido e opção válida geram especificação legível com custo e prazo compatíveis.

**Avaliação negativa:** imagem inválida ou combinação não fabricável é recusada antes de produção.

## 7. Stories e planejamento por sprint

### US-31-01 — Avaliar necessidade e elegibilidade

**Como/quero/para:** Como gestor, quero saber se Custom é adequado ao produto antes de investir.
**Sprint:** S18
**Etapa:** F11
**Prioridade:** P1
**Pontos:** 5
**Dependências:** Nenhuma story interna; observar dependências de capacidades da spec.

**Critérios de aceitação:**

1. **Dado** necessidade real e regras locais confirmadas, **quando** o parecer for preparado, **então** adequação e requisitos serem explicitados.
2. **Dado** somente documentação de outro país, **quando** a elegibilidade for avaliada, **então** o parecer permanecer condicionado à validação local.
3. **Dado** programa disponível na região e conta comprovadamente inelegível, **quando** o parecer for emitido, **então** registrar `not_eligible`, a evidência e as alternativas, sem confundir com indisponibilidade regional.

**Tarefas:** Classificar tipo de personalização; consultar regras; preparar alternativas.
**Evidência de entrega:** Parecer favorável condicionado e parecer de não adequação.

### US-31-02 — Desenhar opções e restrições

**Como/quero/para:** Como operador de produção, quero entradas claras para receber pedidos fabricáveis.
**Sprint:** S18
**Etapa:** F11
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-31-01

**Critérios de aceitação:**

1. **Dado** opções e capacidade confirmadas, **quando** o modelo for criado, **então** cada entrada ter rótulo, limite e restrição.
2. **Dado** combinação não fabricável, **quando** a configuração tentar aceitá-la, **então** o modelo rejeitar a combinação com motivo.

**Tarefas:** Definir schema de opções; validar combinações; preparar instruções.
**Evidência de entrega:** Modelo e exemplos de entradas válidas/inválidas.

### US-31-03 — Validar economia e atendimento

**Como/quero/para:** Como gestor, quero custo e prazo por personalização para vender com capacidade.
**Sprint:** S18
**Etapa:** F11
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-31-02

**Critérios de aceitação:**

1. **Dado** custos e tempos conhecidos, **quando** o cenário ser calculado, **então** adicionais e prazo serem vinculados à opção.
2. **Dado** opção sem custo ou tempo validado, **quando** a proposta avançar, **então** a lacuna impedir ativação dessa opção.

**Tarefas:** Integrar cenários de custos; vincular capacidade; verificar modalidade logística.
**Evidência de entrega:** Matriz opção/custo/prazo e bloqueio de opção incompleta.

### US-31-04 — Testar fluxo do comprador à produção

**Como/quero/para:** Como gestor, quero comprovar o fluxo para evitar pedidos ambíguos.
**Sprint:** S18
**Etapa:** F11
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-31-03

**Critérios de aceitação:**

1. **Dado** entrada válida em teste controlado, **quando** o fluxo ser exercitado, **então** a produção receber especificação equivalente à escolha.
2. **Dado** campo obrigatório perdido na transmissão, **quando** a conferência executar, **então** o fluxo reprovar sem ser marcado pronto.

**Tarefas:** Criar roteiro; simular pedidos; comparar captura e especificação.
**Evidência de entrega:** Relatório de teste ponta a ponta sem pedido comercial não autorizado.

## 8. Definition of Done

- Requisitos RF-31-01 a RF-31-04 demonstrados nos cenários das stories.
- Contrato versionado, campos obrigatórios validados e evidências vinculadas ao contexto autorizado.
- Caminho positivo e falhas do domínio exercitados com dados de teste identificados.
- Nenhuma execução externa ocorre por decisão textual do agente; ações usam autorização e reconciliação aplicáveis.
- Limitações, custos observáveis e pendências documentados; resultados desconhecidos permanecem explícitos.
- Revisão funcional do responsável e integração com as capacidades dependentes demonstradas antes da liberação.

