# SPEC-28 — Agente de Catálogo e Integridade dos Cadastros

**Status:** 🟡 PLANEJADO — proposta para implementação, sem validação da conta.  
**Versão:** 1.0 · **Data:** 2026-12-08 · **Responsável funcional:** Responsável pelo catálogo
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 5, 7.3, 10, 13, 20 e 28.2.
**Dependências de capacidades:** SPEC-25, SPEC-26, SPEC-03, SPEC-37. As dependências devem estar disponíveis antes da integração; atividades no mesmo sprint seguem essa ordem.
**Sprints:** S09, S10. Capacidade de referência de 40 pontos, sujeita a calibração.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo, escopo e limites

Identificar problemas estruturais em produto, ASIN, SKU e oferta e preparar correções sem duplicar catálogo ou presumir controle sobre conteúdo compartilhado.

**Inclui:** status, atributos, categorias, marca, identificadores, variações, erros de processamento e escolha entre produto novo ou oferta existente.

**Não inclui:** decisão comercial de preço, criação irrestrita de ASIN e alteração direta sem proposta autorizada.

**Premissas a validar:** requisitos por categoria e direitos de contribuição serão consultados no contexto validado; cobertura do conector será declarada.

## 2. Requisitos e elementos

- **RF-28-01:** Relacionar produto, ASIN e SKU/oferta no contexto da conta, preservando diferenças de estado.
- **RF-28-02:** Comparar campos observados com ficha validada e requisitos aplicáveis, separando falta de dado e inconsistência.
- **RF-28-03:** Investigar existência de catálogo antes de propor criação de novo produto ou família de variações.
- **RF-28-04:** Gerar correção por campo com versão base, possibilidade de edição, evidências e verificação prevista.

| Elemento | Responsabilidade |
|---|---|
| E-28-01 — Mapa de identidades | relaciona registros e detecta vínculos ambíguos. |
| E-28-02 — Validador estrutural | confere requisitos e variações. |
| E-28-03 — Plano por campo | produz diff e destino correto da alteração. |

## 3. Entradas, saídas e contrato interno proposto

Recebe ficha validada, snapshots de catálogo/oferta, erros de importação e regras da categoria. A origem e a data de cada campo importam.

Contrato lógico interno, independente de endpoints externos. Identificadores são referências, não credenciais. Campos opcionais ausentes devem ser identificados; valores desconhecidos não são inventados.

```json
{
  "product_id": "id",
  "context": {
    "account_id": "id",
    "marketplace_id": "id"
  },
  "links": [
    {
      "asin": "texto",
      "sku": "texto",
      "offer_id": "id"
    }
  ],
  "findings": [
    {
      "field": "attribute",
      "observed": "valor",
      "expected": "valor ou pendência",
      "evidence_refs": [],
      "editable": "yes|no|unknown"
    }
  ],
  "path": "existing_offer|new_catalog|needs_review",
  "proposal": {
    "base_version": "id",
    "changes": [],
    "verification": "critério"
  }
}
```

Retorna mapa de inconsistências e proposta estrutural. Conteúdo textual é encaminhado ao especialista; publicação fica com execução controlada.

## 4. Fluxo, estados e regras

Identidades conferidas → estado coletado → requisitos comparados → caminho de catálogo validado → correção preparada → enviado/confirmado pela camada de execução.

- Não usar SKU isolado como chave global.
- Campo obrigatório desconhecido bloqueia o pacote afetado.
- Variação exige justificativa e regras aplicáveis; não agrupar produtos apenas para herdar desempenho.
- Produto criado e oferta criada são ações distintas.
- Conteúdo não editável exige encaminhamento apropriado, não repetição ilimitada.

## 5. Ferramentas, perguntas e handoffs

**Permitido:** consultar snapshots, ficha, regras e histórico; preparar validação e diff.

**Proibido:** duplicar produto para contornar restrição, alterar marca sem comprovação ou publicar com identidade ambígua.

**Perguntas quando faltarem dados:** o item já existe na Amazon? Qual identificador é comprovado? A diferença é uma variação válida ou outro produto? Quem controla o conteúdo?

**Encaminhamento e conflito:** Saúde trata restrições; Conteúdo prepara textos; Orquestrador decide caminho ambíguo. Nova evidência que conflita com ficha técnica requer validação humana.

**Conclusão do domínio:** inconsistência corrigida e estado verificado ou proposta/limitação claramente encaminhada; submissão aceita não comprova conteúdo efetivo.

## 6. Falhas, requisitos não funcionais e validação

ASIN/SKU ambíguo bloqueia mutação; schema incompleto gera pendência; rejeição da Amazon preserva código e mensagem com dados sensíveis removidos.

Comparações devem ser determinísticas para os mesmos snapshots; registrar base_version e prevenir sobrescrita por proposta desatualizada.

**Avaliação positiva:** atributo obrigatório ausente gera correção com fonte da ficha e requisito regional.

**Avaliação negativa:** item já existente não produz automaticamente novo ASIN.

## 7. Stories e planejamento por sprint

### US-28-01 — Mapear identidades e estados

**Como/quero/para:** Como gestor de catálogo, quero distinguir produto e ofertas para diagnosticar o objeto correto.
**Sprint:** S09
**Etapa:** F05
**Prioridade:** P0
**Pontos:** 5
**Dependências:** Nenhuma story interna; observar dependências de capacidades da spec.

**Critérios de aceitação:**

1. **Dado** produto com ASIN e dois SKUs autorizados, **quando** a análise iniciar, **então** os vínculos e estados aparecerem separadamente.
2. **Dado** SKU igual em contas distintas, **quando** o mapa for montado, **então** não ocorrer união indevida nem acesso cruzado.

**Tarefas:** Resolver chaves compostas; mapear snapshots; classificar vínculos incompletos.
**Evidência de entrega:** Mapa com duas ofertas e colisão de SKU tratada.

### US-28-02 — Validar atributos e restrições estruturais

**Como/quero/para:** Como operador, quero ver campos faltantes e divergentes para corrigir com precisão.
**Sprint:** S09
**Etapa:** F05
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-28-01

**Critérios de aceitação:**

1. **Dado** ficha validada e requisito de categoria, **quando** a comparação executar, **então** cada divergência indicar campo, fonte e ação.
2. **Dado** requisito não obtido para o marketplace, **quando** o validador preparar diagnóstico, **então** a cobertura ser declarada parcial sem inventar obrigatoriedade.

**Tarefas:** Comparar tipos/valores; vincular regras; separar indisponível de inválido.
**Evidência de entrega:** Relatório por campo com requisito confirmado e lacuna.

### US-28-03 — Escolher caminho de catálogo e variações

**Como/quero/para:** Como gestor, quero evitar duplicações para preservar a integridade do catálogo.
**Sprint:** S10
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-28-02

**Critérios de aceitação:**

1. **Dado** correspondência comprovada com item existente, **quando** o caminho de cadastro for decidido, **então** ser proposta oferta existente, não novo item.
2. **Dado** vínculo de variação sem regra validada, **quando** o agrupamento for sugerido, **então** a proposta ficar pendente de validação.

**Tarefas:** Criar decisão de correspondência; comparar identificadores; validar família.
**Evidência de entrega:** Parecer de correspondência e família rejeitada por evidência insuficiente.

### US-28-04 — Preparar correção e conferir resultado

**Como/quero/para:** Como aprovador, quero um diff verificável para autorizar a alteração correta.
**Sprint:** S10
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-28-03

**Critérios de aceitação:**

1. **Dado** campo editável e base atual, **quando** a proposta for emitida, **então** o diff conter origem do novo valor e verificação esperada.
2. **Dado** base alterada após preparação, **quando** a execução for solicitada, **então** ser exigida revisão em vez de sobrescrita.

**Tarefas:** Gerar proposta por destino; registrar base; comparar estado confirmado e rejeições.
**Evidência de entrega:** Diff aprovado e cenário de base desatualizada bloqueado.

## 8. Definition of Done

- Requisitos RF-28-01 a RF-28-04 demonstrados nos cenários das stories.
- Contrato versionado, campos obrigatórios validados e evidências vinculadas ao contexto autorizado.
- Caminho positivo e falhas do domínio exercitados com dados de teste identificados.
- Nenhuma execução externa ocorre por decisão textual do agente; ações usam autorização e reconciliação aplicáveis.
- Limitações, custos observáveis e pendências documentados; resultados desconhecidos permanecem explícitos.
- Revisão funcional do responsável e integração com as capacidades dependentes demonstradas antes da liberação.

