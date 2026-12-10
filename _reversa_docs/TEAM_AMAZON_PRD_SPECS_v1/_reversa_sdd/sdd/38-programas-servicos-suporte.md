# SPEC-38 — Componente de Programas, Serviços e Suporte

**Status:** 🟡 PLANEJADO — proposta para implementação, sem validação da conta.  
**Versão:** 1.0 · **Data:** 2026-12-08 · **Responsável funcional:** Gestor da operação
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 7.2, 12.5, 14, 24.4 e 34.3.
**Dependências de capacidades:** SPEC-25, SPEC-26, SPEC-27, SPEC-33, SPEC-37. As dependências devem estar disponíveis antes da integração; atividades no mesmo sprint seguem essa ordem.
**Sprints:** S19. Capacidade de referência de 40 pontos, sujeita a calibração.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo, escopo e limites

Avaliar programas Amazon por necessidade, disponibilidade, elegibilidade e economia, e organizar encaminhamentos de suporte sem confundir preparação e envio.

**Inclui:** matriz de programas, pareceres comparativos, propostas de adesão/implantação e dossiês de atendimento.

**Não inclui:** aderir automaticamente, afirmar elegibilidade por informação de outro marketplace e enviar mensagens sem autorização específica.

**Premissas a validar:** programas disponíveis e capacidades de comunicação externa serão validados por conta; fluxo assistido é alternativa legítima.

## 2. Requisitos e elementos

- **RF-38-01:** Manter avaliação por programa e marketplace com necessidade, requisitos, elegibilidade, custos e alternativas.
- **RF-38-02:** Classificar recomendação como adequada, condicionada, não adequada ou inconclusiva com evidências.
- **RF-38-03:** Preparar proposta de adesão/implantação separada da análise e respeitar autorização externa.
- **RF-38-04:** Preparar dossiê de suporte com fatos, documentos e pedidos, rastreando envio e resposta apenas quando autorizados.

| Elemento | Responsabilidade |
|---|---|
| E-38-01 — Matriz de programas | compara Custom, logística, marca, A+, Store, promoções e análise conforme disponibilidade. |
| E-38-02 — Parecer de adesão | documenta adequação, economia e requisitos. |
| E-38-03 — Dossiê de suporte | separa rascunho, autorização, envio e acompanhamento. |

## 3. Entradas, saídas e contrato interno proposto

Recebe objetivo, contexto, regras, situação da conta e custos. Custom e logística fornecem análise especializada quando disponíveis; a matriz pode registrar pendência sem depender da sua implantação completa.

Contrato lógico interno, independente de endpoints externos. Identificadores são referências, não credenciais. Campos opcionais ausentes devem ser identificados; valores desconhecidos não são inventados.

```json
{
  "assessment_id": "id",
  "account_id": "id",
  "marketplace_id": "id",
  "program": "texto",
  "need": "texto",
  "eligibility": "confirmed|pending|not_eligible|unknown",
  "economics_ref": "id",
  "recommendation": "suitable|conditional|unsuitable|inconclusive",
  "evidence_refs": [],
  "proposal_ref": null,
  "support": {
    "draft_ref": null,
    "authorization_ref": null,
    "send_status": "not_requested|pending|sent|unknown",
    "external_reference": null
  }
}
```

Entrega parecer, plano de implantação ou pacote de suporte. Nenhum estado sent é inferido de rascunho preparado.

## 4. Fluxo, estados e regras

Necessidade → regras/elegibilidade → economia → parecer → proposta → autorização → implantação/encaminhamento → acompanhamento → verificação.

- Programa é meio para objetivo explícito, não requisito universal.
- Custom deve ser avaliado por personalização real; outras análises seguem o especialista.
- Mensagens externas exigem autorização para destinatário, conteúdo e canal.
- Resposta ou protocolo não prova resolução do problema.
- Repetir envio de resultado desconhecido exige verificar o estado antes.

## 5. Ferramentas, perguntas e handoffs

**Permitido:** ler regras e contexto autorizados; produzir matriz, parecer e rascunhos; solicitar envio pelo executor se houver cobertura e autorização.

**Proibido:** inventar protocolo, comunicar-se como se tivesse enviado, aderir por mera avaliação favorável ou fabricar documentos.

**Perguntas quando faltarem dados:** qual necessidade o serviço resolve? A conta é elegível? Quem fornece comprovantes e autoriza adesão ou contato?

**Encaminhamento e conflito:** Saúde fornece impedimentos; Finanças avalia custos; especialista de domínio valida implantação. Conflito de elegibilidade vira pendência, não recomendação definitiva.

**Conclusão do domínio:** parecer fundamentado ou implantação/atendimento efetivamente verificado no escopo, mantendo dependências externas abertas.

## 6. Falhas, requisitos não funcionais e validação

Programa indisponível vira alternativa não aplicável; acesso negado gera etapa assistida; envio desconhecido não é repetido cegamente.

Proteger documentos e dados da conta; versionar conteúdo enviado; trilha deve identificar aprovador, destinatário, canal e referência externa.

**Avaliação positiva:** serviço adequado com requisitos conhecidos gera proposta concreta e custo explícito.

**Avaliação negativa:** recomendação favorável não dispara adesão ou mensagem externa.

## 7. Stories e planejamento por sprint

### US-38-01 — Construir matriz contextual de programas

**Como/quero/para:** Como gestor, quero conhecer recursos aplicáveis para escolher investimentos úteis.
**Sprint:** S19
**Etapa:** F11
**Prioridade:** P1
**Pontos:** 5
**Dependências:** Nenhuma story interna; observar dependências de capacidades da spec.

**Critérios de aceitação:**

1. **Dado** necessidade e regras locais conhecidas, **quando** o programa for avaliado, **então** benefício, requisitos, cobertura e alternativas aparecerem.
2. **Dado** recurso disponível apenas em outra região, **quando** a matriz for montada, **então** não ser apresentado como disponível na conta.

**Tarefas:** Modelar matriz; vincular fontes; classificar cobertura regional.
**Evidência de entrega:** Matriz com recurso elegível, condicionado e indisponível.

### US-38-02 — Preparar parecer econômico e operacional

**Como/quero/para:** Como gestor, quero recomendação fundamentada para decidir aderir ou não.
**Sprint:** S19
**Etapa:** F11
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-38-01

**Critérios de aceitação:**

1. **Dado** custos e requisitos validados, **quando** o parecer consolidar, **então** adequação e plano de implantação serem justificados.
2. **Dado** custo relevante ou elegibilidade ausente, **quando** a recomendação for emitida, **então** ser condicionada ou inconclusiva.

**Tarefas:** Relacionar Finanças e domínio; comparar alternativas; gerar proposta separada.
**Evidência de entrega:** Parecer com pressupostos e decisão recomendada.

### US-38-03 — Preparar e autorizar suporte

**Como/quero/para:** Como gestor, quero revisar o contato com a Amazon para encaminhar fatos corretos.
**Sprint:** S19
**Etapa:** F11
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-38-02

**Critérios de aceitação:**

1. **Dado** caso com evidências e rascunho, **quando** a revisão ocorrer, **então** destinatário, canal, conteúdo e anexos serem verificáveis.
2. **Dado** ausência de autorização de envio, **quando** o dossiê ficar pronto, **então** permanecer não enviado.

**Tarefas:** Montar dossiê; minimizar dados; versionar mensagem e aprovação.
**Evidência de entrega:** Rascunho revisável com estado explícito de não envio.

### US-38-04 — Acompanhar implantação e respostas

**Como/quero/para:** Como gestor, quero verificar o encaminhamento para distinguir protocolo de solução.
**Sprint:** S19
**Etapa:** F11
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-38-03

**Critérios de aceitação:**

1. **Dado** ação autorizada enviada ou executada de modo assistido, **quando** a referência ser registrada, **então** o histórico mostrar fonte, data e próximo acompanhamento.
2. **Dado** resposta recebida sem resolver a causa, **quando** o caso for avaliado, **então** não ser encerrado como resolvido.

**Tarefas:** Registrar estado externo; reconciliar envio; vincular resposta e resolução.
**Evidência de entrega:** Histórico de protocolo, resposta e critério de resolução.

## 8. Definition of Done

- Requisitos RF-38-01 a RF-38-04 demonstrados nos cenários das stories.
- Contrato versionado, campos obrigatórios validados e evidências vinculadas ao contexto autorizado.
- Caminho positivo e falhas do domínio exercitados com dados de teste identificados.
- Nenhuma execução externa ocorre por decisão textual do agente; ações usam autorização e reconciliação aplicáveis.
- Limitações, custos observáveis e pendências documentados; resultados desconhecidos permanecem explícitos.
- Revisão funcional do responsável e integração com as capacidades dependentes demonstradas antes da liberação.

