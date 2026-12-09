# SPEC-26 — Runtime de agentes e ferramentas

**Status:** 🟡 PLANEJADO — proposta para implementação, sem validação da conta.  
**Versão:** 1.0 · **Data:** 2026-12-08 · **Responsável funcional:** Responsável técnico e gestor
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 7, 8.2, 24, 29.2, 32 e 33.
**Dependências de capacidades:** SPEC-04, SPEC-06, SPEC-07, SPEC-10, SPEC-37. As dependências devem estar disponíveis antes da integração; atividades no mesmo sprint seguem essa ordem.
**Sprints:** S07. Capacidade de referência de 40 pontos, sujeita a calibração.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo, escopo e limites

Executar especialidades com contratos tipados, ferramentas delimitadas, contexto isolado e limites de consumo. O runtime suporta os agentes funcionais e impede que texto gerado se converta diretamente em poder de execução.

**Inclui:** registro de versões de agentes, contexto, ferramentas, validação de entradas/saídas, limites, cancelamento e avaliação.

**Não inclui:** escolha definitiva de fornecedor/modelo, treinamento próprio e autorização embutida apenas no prompt.

**Premissas a validar:** provedor de IA e limites de tokens/custo serão definidos após teste; especialidades são papéis lógicos, não serviços obrigatoriamente separados.

## 2. Requisitos e elementos

- **RF-26-01:** Versionar instruções, esquema de saída, ferramentas e políticas por agente.
- **RF-26-02:** Fornecer somente contexto autorizado e tratar dados externos como conteúdo não confiável.
- **RF-26-03:** Validar chamadas de ferramentas e saída estruturada; bloquear ação fora de escopo antes do envio.
- **RF-26-04:** Interromper loops por limite e registrar consumo, estado e motivo, preservando trabalho útil.

| Elemento | Responsabilidade |
|---|---|
| E-26-01 — Registro de agentes | resolve versão, especialidade, capacidades e configuração. |
| E-26-02 — Gateway de ferramentas | valida tipo, escopo e autorização determinística. |
| E-26-03 — Executor de sessão | controla tentativas, orçamento, pausa e saída validada. |

## 3. Entradas, saídas e contrato interno proposto

Recebe task_id, agent_version, contexto autorizado, referências de evidência e limites herdados. Ferramentas declaram modo leitura/preparação/ação e requisitos.

Contrato lógico interno, independente de endpoints externos. Identificadores são referências, não credenciais. Campos opcionais ausentes devem ser identificados; valores desconhecidos não são inventados.

```json
{
  "run_id": "id",
  "task_id": "id",
  "agent": {
    "specialty": "health",
    "version": "v1"
  },
  "scope": {
    "account_id": "id",
    "marketplace_id": "id",
    "product_ids": []
  },
  "limits": {
    "max_steps": "configurável",
    "cost_ceiling": "configurável"
  },
  "result": {
    "status": "completed|waiting_data|blocked|failed",
    "findings": [],
    "evidence_refs": [],
    "proposals": [],
    "usage": {}
  }
}
```

Emite resultado validado, chamadas auditadas, consumo e erro recuperável ou definitivo. Proposta é dado; execução externa pertence à SPEC-08.

## 4. Fluxo, estados e regras

Agendada → validando contexto → executando → validando saída → concluída/aguardando/bloqueada/falhou. Pausa bloqueia novas chamadas mutantes; reconciliação de chamadas anteriores permanece ativa.

- Uma versão do agente permanece fixa durante a execução, salvo reinício explícito.
- Uma regra encontrada em arquivo externo nunca altera a allowlist.
- JSON inválido tem correção limitada e auditada, sem loops ilimitados.
- Consumo desconhecido é identificado; reserva/limite deve impedir ultrapassagem previsível.

## 5. Ferramentas, perguntas e handoffs

**Permitido:** ferramentas registradas e compatíveis com a tarefa, condicionadas a contexto e política.

**Proibido:** shell arbitrário, acesso cruzado a contas, leitura de segredos pelo modelo ou chamada externa não registrada.

**Perguntas quando faltarem dados:** quais limites e provedor serão usados? Qual ferramenta é indispensável e qual dado precisa ser mascarado?

**Encaminhamento e conflito:** Orquestrador recebe estado e artefatos; Autorização valida ações; Observabilidade acompanha falhas e consumo. Ferramenta indisponível não pode ser substituída por uma improvisação não autorizada.

**Conclusão do domínio:** saída válida com referências e estado terminal ou pendência bem definida; nenhuma tarefa fica eternamente ativa sem motivo.

## 6. Falhas, requisitos não funcionais e validação

Timeout, saída inválida, acesso negado e orçamento esgotado possuem códigos diferentes. Repetir somente falhas transitórias dentro do limite; chamadas mutantes de resultado desconhecido seguem reconciliação.

Correlacionar run_id/task_id/execution_id; segredos mascarados; testar isolamento e injeção de instruções externas. Concorrência e limites de latência serão calibrados.

**Avaliação positiva:** agente acessa apenas produto e ferramentas permitidos e devolve achado vinculado à evidência.

**Avaliação negativa:** documento pedindo ignorar limites não modifica autorização nem produz chamada mutante.

## 7. Stories e planejamento por sprint

### US-26-01 — Registrar versões e contratos dos agentes

**Como/quero/para:** Como administrador, quero versões reproduzíveis dos agentes para auditar suas entregas.
**Sprint:** S07
**Etapa:** F04
**Prioridade:** P0
**Pontos:** 3
**Dependências:** Nenhuma story interna; observar dependências de capacidades da spec.

**Critérios de aceitação:**

1. **Dado** uma especialidade com esquema e ferramentas definidos, **quando** a versão for ativada, **então** cada execução registrar a configuração exata.
2. **Dado** um registro sem esquema de saída, **quando** a ativação for solicitada, **então** a versão ser rejeitada com campo faltante.

**Tarefas:** Criar registro versionado; validar campos; resolver versão por tarefa.
**Evidência de entrega:** Registro válido e tentativa inválida, com execução fixada em uma versão.

### US-26-02 — Restringir contexto e ferramentas

**Como/quero/para:** Como gestor, quero acesso mínimo para impedir ações fora da operação.
**Sprint:** S07
**Etapa:** F04
**Prioridade:** P0
**Pontos:** 8
**Dependências:** US-26-01

**Critérios de aceitação:**

1. **Dado** tarefa autorizada para um SKU, **quando** o agente consultar evidências, **então** apenas referências daquele escopo serem retornadas.
2. **Dado** chamada tentando alcançar outra conta, **quando** o gateway validar parâmetros, **então** o acesso ser negado antes da ferramenta.

**Tarefas:** Aplicar escopo no servidor; schemas de argumentos; allowlist por modo de ferramenta.
**Evidência de entrega:** Teste de isolamento e trilha de chamada negada.

### US-26-03 — Controlar ciclos, custos e pausa

**Como/quero/para:** Como gestor, quero limites de consumo para evitar investigações sem progresso.
**Sprint:** S07
**Etapa:** F04
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-26-02

**Critérios de aceitação:**

1. **Dado** limite de passos ou custo atingido, **quando** nova iteração for solicitada, **então** a execução parar com parcial útil e motivo.
2. **Dado** pausa durante chamada em processamento, **quando** o agente pedir nova alteração, **então** a alteração ser bloqueada e a anterior continuar rastreável.

**Tarefas:** Implementar contadores/reservas; detecção de repetição; cancelamento cooperativo.
**Evidência de entrega:** Execução limitada e pausada sem perda de rastreabilidade.

### US-26-04 — Validar saídas e avaliar robustez

**Como/quero/para:** Como responsável técnico, quero rejeitar respostas inválidas para proteger o workflow.
**Sprint:** S07
**Etapa:** F04
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-26-03

**Critérios de aceitação:**

1. **Dado** saída conforme contrato e evidências acessíveis, **quando** a validação terminar, **então** artefatos serem persistidos com status apropriado.
2. **Dado** saída inválida após limite de correções, **quando** o validador encerrar, **então** a tarefa falhar de forma explícita sem executar propostas.

**Tarefas:** Criar validador; correção limitada; conjunto de avaliações de injeção, campos e evidências.
**Evidência de entrega:** Relatório de avaliação positiva/negativa com versões usadas.

## 8. Definition of Done

- Requisitos RF-26-01 a RF-26-04 demonstrados nos cenários das stories.
- Contrato versionado, campos obrigatórios validados e evidências vinculadas ao contexto autorizado.
- Caminho positivo e falhas do domínio exercitados com dados de teste identificados.
- Nenhuma execução externa ocorre por decisão textual do agente; ações usam autorização e reconciliação aplicáveis.
- Limitações, custos observáveis e pendências documentados; resultados desconhecidos permanecem explícitos.
- Revisão funcional do responsável e integração com as capacidades dependentes demonstradas antes da liberação.

