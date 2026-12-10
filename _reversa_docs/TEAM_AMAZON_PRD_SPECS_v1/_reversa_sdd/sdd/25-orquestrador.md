# SPEC-25 — Orquestrador — coordenação estratégica e operacional

**Status:** 🟡 PLANEJADO — proposta para implementação, sem validação da conta.  
**Versão:** 1.0 · **Data:** 2026-12-08 · **Responsável funcional:** Gestor da operação
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 7.1, 8, 9, 11, 12 e 25.
**Dependências de capacidades:** SPEC-05, SPEC-06, SPEC-26. As dependências devem estar disponíveis antes da integração; atividades no mesmo sprint seguem essa ordem.
**Sprints:** S08, S10. Capacidade de referência de 40 pontos, sujeita a calibração.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo, escopo e limites

Converter objetivos do gestor e sinais da operação em investigações, planos e decisões rastreáveis. O Orquestrador é o principal interlocutor e coordena especialistas sem substituir os controles determinísticos de execução.

**Inclui:** triagem, decomposição de tarefas, prioridades, dependências, síntese, entrevista adaptativa e revisão do resultado.

**Não inclui:** execução direta de mudanças externas, concessão de permissões ou promessa de resultado comercial.

**Premissas a validar:** produtos prioritários e critérios comerciais serão definidos pelo gestor; a primeira operação poderá funcionar por importação e etapas assistidas.

## 2. Requisitos e elementos

- **RF-25-01:** Criar um plano com objetivo, escopo, responsável, tarefas, critérios de conclusão e fontes para cada demanda executável.
- **RF-25-02:** Consultar memória antes de perguntar; classificar lacunas em necessárias à decisão ou complementares.
- **RF-25-03:** Ordenar trabalho por impedimentos, impacto, esforço e dependências e registrar conflitos entre especialistas.
- **RF-25-04:** Produzir síntese separando fatos, hipóteses, propostas, autorizações necessárias e verificações pendentes.

| Elemento | Responsabilidade |
|---|---|
| E-25-01 — Triagem | distingue pergunta informativa de pedido executável e detecta repetição. |
| E-25-02 — Planejador | gera grafo de tarefas e seleciona apenas especialidades necessárias. |
| E-25-03 — Consolidador | reúne conclusões com evidências e recomenda próximo passo. |

## 3. Entradas, saídas e contrato interno proposto

Recebe comando, contexto de conta/marketplace, produto/caso opcional, memória autorizada e resultados dos agentes. Eventos de alerta entram como demandas identificadas e deduplicáveis.

Contrato lógico interno, independente de endpoints externos. Identificadores são referências, não credenciais. Campos opcionais ausentes devem ser identificados; valores desconhecidos não são inventados.

```json
{
  "command_id": "id",
  "context": {
    "operation_id": "id",
    "account_id": "id",
    "marketplace_id": "id"
  },
  "intent": "diagnose|prepare|explain|pause",
  "objective": "texto",
  "plan": {
    "case_id": "id",
    "tasks": [
      {
        "specialty": "catalog",
        "goal": "texto",
        "depends_on": [],
        "completion": "critério"
      }
    ]
  },
  "summary": {
    "facts": [],
    "hypotheses": [],
    "missing_data": [],
    "next_action": "texto"
  }
}
```

Emite plano versionado, tarefas e resumo referenciado. Solicitações externas tornam-se propostas; a aprovação não é inferida de uma resposta informativa.

## 4. Fluxo, estados e regras

Recebido → contextualizado → planejado → em acompanhamento → sintetizado → aguardando verificação ou concluído. Pergunta pendente não bloqueia tarefas independentes. Alterações do plano preservam versões.

- Não declarar resolvido apenas porque os especialistas entregaram textos.
- Conflitos de orçamento, capacidade e conformidade devem aparecer na decisão.
- Comandos repetidos vinculam o trabalho existente antes de abrir duplicatas.
- Prioridade automática pode ordenar a fila, mas não ampliar a autorização.

## 5. Ferramentas, perguntas e handoffs

**Permitido:** leitura de dossiês, métricas, regras e tarefas; criação de planos; acionamento dos especialistas habilitados.

**Proibido:** alterar conta, preço, listing ou orçamento sem passar pelos serviços de autorização e execução.

**Perguntas quando faltarem dados:** qual produto, período e resultado esperado faltam? Qual decisão depende de preferência humana? Não pedir senha ou dados já confirmados.

**Encaminhamento e conflito:** Conta/Catálogo para aptidão; Mercado/Conteúdo para relevância; Logística/Finanças antes de expansão; Inteligência para medição. Divergência não resolvida gera decisão explícita para o gestor.

**Conclusão do domínio:** plano cumprido com evidências de verificação, ou investigação encerrada como inconclusiva com justificativa e próximos passos.

## 6. Falhas, requisitos não funcionais e validação

Contexto ambíguo exige esclarecimento; especialista indisponível mantém tarefa aguardando; retorno incompatível é rejeitado com erro estruturado, sem síntese inventada.

Toda tarefa herda isolamento da operação. Aplicar limite de iterações/custo e registrar versões de instruções/modelo; prazos de resposta serão calibrados no piloto.

**Avaliação positiva:** queda de visitas com restrição de catálogo gera primeiro investigação de aptidão e só depois considera aquisição.

**Avaliação negativa:** pedido de ampliar Ads com falta de capacidade não produz campanha nem omite a divergência.

## 7. Stories e planejamento por sprint

### US-25-01 — Receber e contextualizar demandas

**Como/quero/para:** Como gestor, quero transformar meu pedido em trabalho contextualizado para acompanhar sua execução.
**Sprint:** S08
**Etapa:** F05
**Prioridade:** P0
**Pontos:** 5
**Dependências:** Nenhuma story interna; observar dependências de capacidades da spec.

**Critérios de aceitação:**

1. **Dado** um comando com conta e produtos identificados, **quando** a triagem classificar o pedido como investigação, **então** um caso e objetivo forem vinculados ao contexto selecionado.
2. **Dado** um pedido sem produto identificável, **quando** a ambiguidade impedir o diagnóstico, **então** ser feita uma pergunta objetiva sem abrir ações externas.

**Tarefas:** Implementar classificação de intenção; resolução de contexto; deduplicação por comando e vínculo ao caso.
**Evidência de entrega:** Demonstração de comando informativo, executável e repetido com seus registros.

### US-25-02 — Planejar tarefas e dependências

**Como/quero/para:** Como gestor, quero um plano com responsáveis e critérios para saber o que será feito.
**Sprint:** S08
**Etapa:** F05
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-25-01

**Critérios de aceitação:**

1. **Dado** um caso de baixa visibilidade, **quando** o plano for preparado, **então** aptidão e linha de base precederem propostas de tráfego.
2. **Dado** duas tarefas com dependência circular, **quando** o plano for validado, **então** o ciclo impedir despacho e exigir revisão.

**Tarefas:** Criar plano versionado; validar DAG; mapear especialidades e critérios de conclusão.
**Evidência de entrega:** Plano de caso exemplo com ordem de despacho e rejeição de ciclo.

### US-25-03 — Resolver divergências e lacunas

**Como/quero/para:** Como gestor, quero ver conflitos e perguntas relevantes para decidir com contexto.
**Sprint:** S10
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-25-02

**Critérios de aceitação:**

1. **Dado** Ads propondo expansão e Logística apontando capacidade insuficiente, **quando** a síntese consolidar resultados, **então** o conflito e alternativas aparecerem com referências.
2. **Dado** custo essencial ausente, **quando** uma proposta depender de margem, **então** a decisão financeira permanecer pendente sem valor inventado.

Em F06, o cenário Ads/Logística usa saídas sintéticas dos contratos futuros, identificadas como fixtures. Não comprova integração desses agentes, entregues em F08/F12. Reexecutar com agentes reais na integração de F12; o MVP também deve demonstrar conflito com os especialistas já disponíveis.

**Tarefas:** Implementar registro de conflito; seleção de perguntas; continuidade de tarefas independentes.
**Evidência de entrega:** Caso com divergência, pergunta e tarefas não dependentes concluídas.

### US-25-04 — Concluir com verificação e aprendizado

**Como/quero/para:** Como gestor, quero um encerramento fundamentado para distinguir execução de resultado.
**Sprint:** S10
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-25-03

**Critérios de aceitação:**

1. **Dado** correção aplicada e verificada, **quando** o plano encerrar, **então** serem registrados evidência e próximo acompanhamento.
2. **Dado** alteração enviada com resultado desconhecido, **quando** o agente tentar concluir, **então** o caso continuar em verificação, sem declarar resolução.

**Tarefas:** Validar critérios do plano; consolidar fontes; gravar aprendizado e limitações.
**Evidência de entrega:** Relatório final de um caso resolvido e outro inconclusivo.

## 8. Definition of Done

- Requisitos RF-25-01 a RF-25-04 demonstrados nos cenários das stories.
- Contrato versionado, campos obrigatórios validados e evidências vinculadas ao contexto autorizado.
- Caminho positivo e falhas do domínio exercitados com dados de teste identificados.
- Nenhuma execução externa ocorre por decisão textual do agente; ações usam autorização e reconciliação aplicáveis.
- Limitações, custos observáveis e pendências documentados; resultados desconhecidos permanecem explícitos.
- Revisão funcional do responsável e integração com as capacidades dependentes demonstradas antes da liberação.

