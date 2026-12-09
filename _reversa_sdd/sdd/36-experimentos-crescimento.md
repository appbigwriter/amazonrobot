# SPEC-36 — Componente de Experimentos e Crescimento

**Status:** 🟡 PLANEJADO — proposta para implementação, sem validação da conta.  
**Versão:** 1.0 · **Data:** 2026-12-08 · **Responsável funcional:** Gestor comercial e responsável analítico
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 7.10, 12, 21 e 27.4.
**Dependências de capacidades:** SPEC-05, SPEC-35, SPEC-07, SPEC-08. As dependências devem estar disponíveis antes da integração; atividades no mesmo sprint seguem essa ordem.
**Sprints:** S21. Capacidade de referência de 40 pontos, sujeita a calibração.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo, escopo e limites

Gerenciar hipóteses e intervenções com medição e limites, evitando que toda mudança seja tratada como sucesso ou experimento causal.

**Inclui:** cadastro de experimentos, desenho, autorização de intervenções, acompanhamento, avaliação e decisão.

**Não inclui:** garantia de testes A/B nativos, significância presumida e execução externa independente de autorização.

**Premissas a validar:** o desenho disponível pode ser observacional; tamanho de amostra e duração serão definidos por objetivo, risco e dados.

## 2. Requisitos e elementos

- **RF-36-01:** Registrar hipótese, população, intervenção, métrica principal, proteções, custo e critérios de decisão antes de iniciar.
- **RF-36-02:** Distinguir comparação observacional, teste controlado e recursos nativos cuja disponibilidade seja confirmada.
- **RF-36-03:** Vincular intervenção à proposta aprovada e preservar mudanças simultâneas, desvios e interrupções.
- **RF-36-04:** Encerrar como favorável, desfavorável ou inconclusivo com decisão e aprendizado, sem alterar retrospectivamente o critério sem histórico.

| Elemento | Responsabilidade |
|---|---|
| E-36-01 — Ficha de experimento | formaliza pergunta e desenho. |
| E-36-02 — Monitor de proteções | acompanha limites de custo e operação. |
| E-36-03 — Registro de avaliação | preserva resultado, desvios e decisão. |

## 3. Entradas, saídas e contrato interno proposto

Recebe hipótese, produtos, linha de base, métricas, intervenção proposta e limites. Recursos externos de teste dependem da matriz de capacidades.

Contrato lógico interno, independente de endpoints externos. Identificadores são referências, não credenciais. Campos opcionais ausentes devem ser identificados; valores desconhecidos não são inventados.

```json
{
  "experiment_id": "id",
  "hypothesis": "texto",
  "design": "observational|controlled|native_if_available",
  "population": [],
  "intervention_proposal_ref": "id",
  "primary_metric": "id",
  "guardrails": [],
  "baseline_ref": "id",
  "decision_rules": [],
  "budget_policy_ref": "id",
  "status": "draft|ready|running|paused|evaluating|closed",
  "result": "favorable|unfavorable|inconclusive|null"
}
```

Entrega plano versionado, monitoramento, avaliação e decisão de manter/reverter/iterar conforme limites reais de reversão.

## 4. Fluxo, estados e regras

Rascunho → pronto → autorizado → em execução → avaliando → encerrado. Pausa/interrupção tem causa registrada; dados continuam preservados.

- Critério de avaliação deve anteceder execução.
- Mudança material do desenho cria versão e indica se o teste continua comparável.
- Proteções de margem, capacidade e custo podem interromper o teste.
- Só afirmar causalidade compatível com o desenho e dados.

## 5. Ferramentas, perguntas e handoffs

**Permitido:** consultar métricas, preparar desenhos, acompanhar limites e solicitar intervenção pelo executor.

**Proibido:** ativar teste sem proposta autorizada, editar dados para favorecer hipótese ou inventar ferramenta nativa.

**Perguntas quando faltarem dados:** qual hipótese, métrica, população e perda tolerável? Quais mudanças precisam permanecer estáveis?

**Encaminhamento e conflito:** Inteligência desenha/avalia; domínio executante prepara intervenção; Finanças/Logística definem proteções. Conflitos levam a revisão do desenho antes de iniciar.

**Conclusão do domínio:** resultado e decisão documentados, incluindo inconclusivo; execução encerrada e alterações remanescentes identificadas.

## 6. Falhas, requisitos não funcionais e validação

Falta de métrica impede prontidão; desvio relevante suspende interpretação; falha no conector não pode ser interpretada como resultado de negócio.

Versionar desenho e cortes de dados; manter critérios originais; testes de proteção não devem depender de interpretação do modelo.

**Avaliação positiva:** experimento com custo máximo é interrompido ao alcançar limite e preserva dados.

**Avaliação negativa:** poucas observações não geram resultado positivo por conveniência.

## 7. Stories e planejamento por sprint

### US-36-01 — Preparar desenho de experimento

**Como/quero/para:** Como gestor, quero formalizar uma hipótese para avaliar mudanças.
**Sprint:** S21
**Etapa:** F13
**Prioridade:** P1
**Pontos:** 5
**Dependências:** Nenhuma story interna; observar dependências de capacidades da spec.

**Critérios de aceitação:**

1. **Dado** hipótese e fontes disponíveis, **quando** o desenho ser criado, **então** métrica, população, proteções e decisão estarem definidos.
2. **Dado** métrica principal sem fonte, **quando** o teste tentar ficar pronto, **então** a prontidão ser recusada.

**Tarefas:** Criar ficha; validar campos; classificar desenho observacional/controlado.
**Evidência de entrega:** Plano completo e plano bloqueado por métrica ausente.

### US-36-02 — Vincular autorização e intervenção

**Como/quero/para:** Como aprovador, quero saber o que mudará para autorizar o teste.
**Sprint:** S21
**Etapa:** F13
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-36-01

**Critérios de aceitação:**

1. **Dado** plano aprovado e proposta correspondente, **quando** o início for solicitado, **então** executor receber versão e limites corretos.
2. **Dado** intervenção alterada após aprovação, **quando** o teste iniciar, **então** ser exigida revisão antes de executar.

**Tarefas:** Vincular propostas; fixar versão; iniciar por autorização.
**Evidência de entrega:** Teste iniciado com versão e tentativa desatualizada bloqueada.

### US-36-03 — Monitorar proteções e desvios

**Como/quero/para:** Como gestor, quero interromper riscos para preservar orçamento e operação.
**Sprint:** S21
**Etapa:** F13
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-36-02

**Critérios de aceitação:**

1. **Dado** limite de custo ou capacidade atingido, **quando** o monitor avaliar, **então** nova execução ser bloqueada e pausa registrada.
2. **Dado** fonte de proteção sem atualização, **quando** o monitor não conseguir validar, **então** aplicar política conservadora configurada e avisar limitação.

**Tarefas:** Avaliar guardrails; registrar desvios; integrar pausa e notificações.
**Evidência de entrega:** Interrupção por limite e tratamento de dado defasado.

### US-36-04 — Avaliar e registrar decisão

**Como/quero/para:** Como gestor, quero aprendizado documentado para decidir continuidade.
**Sprint:** S21
**Etapa:** F13
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-36-03

**Critérios de aceitação:**

1. **Dado** dados adequados e critérios originais, **quando** a avaliação encerrar, **então** resultado e decisão serem vinculados às evidências.
2. **Dado** desvio ou amostra insuficiente, **quando** a hipótese ser avaliada, **então** o resultado poder ser inconclusivo sem critério retroativo oculto.

**Tarefas:** Consolidar cortes; comparar critérios; registrar decisão e versão.
**Evidência de entrega:** Avaliação favorável e inconclusiva com limitações.

## 8. Definition of Done

- Requisitos RF-36-01 a RF-36-04 demonstrados nos cenários das stories.
- Contrato versionado, campos obrigatórios validados e evidências vinculadas ao contexto autorizado.
- Caminho positivo e falhas do domínio exercitados com dados de teste identificados.
- Nenhuma execução externa ocorre por decisão textual do agente; ações usam autorização e reconciliação aplicáveis.
- Limitações, custos observáveis e pendências documentados; resultados desconhecidos permanecem explícitos.
- Revisão funcional do responsável e integração com as capacidades dependentes demonstradas antes da liberação.

