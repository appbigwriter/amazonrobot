# SPEC-27 — Agente de Saúde da Conta e Conformidade

**Status:** 🟡 PLANEJADO — proposta para implementação, sem validação da conta.  
**Versão:** 1.0 · **Data:** 2026-12-08 · **Responsável funcional:** Gestor da operação
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 7.2, 10, 14, 24 e 32.
**Dependências de capacidades:** SPEC-25, SPEC-26, SPEC-03, SPEC-37. As dependências devem estar disponíveis antes da integração; atividades no mesmo sprint seguem essa ordem.
**Sprints:** S09, S10. Capacidade de referência de 40 pontos, sujeita a calibração.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo, escopo e limites

Identificar pendências e restrições observáveis que comprometem aptidão e continuidade da operação, com diagnóstico referenciado e próximos passos proporcionais.

**Inclui:** triagem de avisos, documentação, restrições, regras e preparo de orientações ou rascunhos de suporte.

**Não inclui:** garantia de aprovação, aconselhamento profissional especializado substitutivo e envio automático de mensagens.

**Premissas a validar:** a cobertura de saúde/configurações da conta dependerá de acesso validado; relatórios e observações assistidas podem ser fontes.

## 2. Requisitos e elementos

- **RF-27-01:** Inventariar avisos com estado, data, escopo e fonte, sem inferir ausência de problema de dados ausentes.
- **RF-27-02:** Relacionar requisitos aplicáveis à conta/produto com fonte, marketplace e vigência observada.
- **RF-27-03:** Classificar achados por evidência, gravidade, dependência e necessidade de comprovação.
- **RF-27-04:** Preparar correção ou encaminhamento com documentos necessários e critério verificável de resolução.

| Elemento | Responsabilidade |
|---|---|
| E-27-01 — Triagem de avisos | normaliza ocorrências sem alterar seu significado. |
| E-27-02 — Verificador de aplicabilidade | relaciona regras e contexto regional. |
| E-27-03 — Dossiê de correção | organiza comprovações, proposta e suporte. |

## 3. Entradas, saídas e contrato interno proposto

Recebe estado acessível da conta, avisos, documentos, contexto de produto e regras da base. Referências devem preservar origem e data de observação.

Contrato lógico interno, independente de endpoints externos. Identificadores são referências, não credenciais. Campos opcionais ausentes devem ser identificados; valores desconhecidos não são inventados.

```json
{
  "account_id": "id",
  "marketplace_id": "id",
  "observed_at": "ISO-8601",
  "findings": [
    {
      "type": "account|restriction|documentation|claim",
      "classification": "confirmed|hypothesis|unavailable",
      "severity": "critical|high|normal",
      "evidence_refs": [],
      "rule_refs": [],
      "required_documents": [],
      "next_action": "texto",
      "completion": "critério"
    }
  ]
}
```

Retorna achados e tarefas de correção; eventual rascunho de suporte é marcado como não enviado.

## 4. Fluxo, estados e regras

Fontes coletadas → avisos classificados → regras contextualizadas → plano de correção → verificação. Uma restrição não desaparece do histórico após resolução.

- Ausência de acesso não é confirmação de saúde.
- Documentos faltantes permanecem pendentes e não são reconstruídos pela IA.
- Regra de outro marketplace pode servir como pista, não como obrigação automaticamente aplicável.
- Comunicação externa exige ação autorizada separada.

## 5. Ferramentas, perguntas e handoffs

**Permitido:** consultar avisos autorizados, documentos e regras; propor perguntas, casos e rascunhos.

**Proibido:** editar documento comprobatório para simular validade, garantir aprovação ou enviar contestação sem autorização.

**Perguntas quando faltarem dados:** qual aviso aparece, desde quando, qual escopo e quais documentos reais existem? Quem pode validar a informação?

**Encaminhamento e conflito:** Catálogo trata atributos; Conteúdo trata alegações; Programas/Suporte conduz o pacote de atendimento. Conflito entre regra e produto deve bloquear publicação afetada até esclarecer.

**Conclusão do domínio:** correção confirmada ou investigação encerrada com limitação externa, responsável e próximo passo; nunca confundir encaminhamento com problema resolvido.

## 6. Falhas, requisitos não funcionais e validação

Aviso incompleto gera solicitação da evidência; regra conflitante vira pendência; documento inacessível não é resumido como se tivesse sido lido.

Redigir resumos sem segredos ou dados pessoais desnecessários; preservar conteúdo original de aviso e auditar a classificação.

**Avaliação positiva:** aviso de documentação gera pendência específica e lista de comprovações reais.

**Avaliação negativa:** não encontrar o aviso via conector limitado não produz selo de conta saudável.

## 7. Stories e planejamento por sprint

### US-27-01 — Inventariar avisos e cobertura da conta

**Como/quero/para:** Como gestor, quero saber quais pendências foram observadas e onde faltam dados.
**Sprint:** S09
**Etapa:** F05
**Prioridade:** P0
**Pontos:** 5
**Dependências:** Nenhuma story interna; observar dependências de capacidades da spec.

**Critérios de aceitação:**

1. **Dado** avisos obtidos por fonte autorizada, **quando** a triagem executar, **então** cada ocorrência mostrar origem, data e escopo.
2. **Dado** fonte sem acesso aos avisos, **quando** o agente avaliar saúde, **então** a cobertura aparecer indisponível, sem concluir ausência de pendências.

**Tarefas:** Mapear fontes; normalizar aviso; preservar original e cobertura.
**Evidência de entrega:** Inventário com aviso realista de teste e lacuna de acesso.

### US-27-02 — Relacionar regras e documentação

**Como/quero/para:** Como operador, quero requisitos contextualizados para reunir os documentos corretos.
**Sprint:** S09
**Etapa:** F05
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-27-01

**Critérios de aceitação:**

1. **Dado** regra aplicável com contexto e data, **quando** o achado exigir comprovação, **então** a lista de documentos indicar a fonte.
2. **Dado** única referência de outra região, **quando** a aplicabilidade for avaliada, **então** o requisito permanecer a validar.

**Tarefas:** Vincular base de regras; identificar comprovações; gerar perguntas.
**Evidência de entrega:** Matriz aviso/regra/documento com caso de região divergente.

### US-27-03 — Preparar correção e escalonamento

**Como/quero/para:** Como gestor, quero um plano de correção para tratar os impedimentos prioritários.
**Sprint:** S10
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-27-02

**Critérios de aceitação:**

1. **Dado** restrição confirmada com ação identificada, **quando** o agente preparar o plano, **então** haver responsável, documentos e critério de resolução.
2. **Dado** pedido de enviar contestação sem permissão, **quando** o plano for consolidado, **então** ser entregue apenas rascunho e pendência de autorização.

**Tarefas:** Criar tarefas por gravidade; encaminhar Catálogo/Conteúdo; gerar pacote de suporte.
**Evidência de entrega:** Plano e rascunho não enviado vinculados ao caso.

### US-27-04 — Verificar resolução e recorrência

**Como/quero/para:** Como gestor, quero comprovar a resolução para evitar encerramentos prematuros.
**Sprint:** S10
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-27-03

**Critérios de aceitação:**

1. **Dado** estado posterior indicando regularização, **quando** a verificação comparar a ocorrência, **então** a resolução registrar fonte e data.
2. **Dado** apenas documento submetido sem resposta, **quando** a conclusão for solicitada, **então** o caso permanecer em verificação ou aguardando dependência.

**Tarefas:** Implementar comparação de estado; registrar recorrência; manter próximo passo.
**Evidência de entrega:** Um caso confirmado resolvido e outro aguardando processamento.

## 8. Definition of Done

- Requisitos RF-27-01 a RF-27-04 demonstrados nos cenários das stories.
- Contrato versionado, campos obrigatórios validados e evidências vinculadas ao contexto autorizado.
- Caminho positivo e falhas do domínio exercitados com dados de teste identificados.
- Nenhuma execução externa ocorre por decisão textual do agente; ações usam autorização e reconciliação aplicáveis.
- Limitações, custos observáveis e pendências documentados; resultados desconhecidos permanecem explícitos.
- Revisão funcional do responsável e integração com as capacidades dependentes demonstradas antes da liberação.

