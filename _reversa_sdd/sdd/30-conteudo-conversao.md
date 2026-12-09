# SPEC-30 — Agente de Conteúdo e Conversão

**Status:** 🟡 PLANEJADO — proposta para implementação, sem validação da conta.  
**Versão:** 1.0 · **Data:** 2026-12-08 · **Responsável funcional:** Responsável por produto/conteúdo
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 7.5, 13, 20 e 23.
**Dependências de capacidades:** SPEC-25, SPEC-26, SPEC-28, SPEC-29, SPEC-37. As dependências devem estar disponíveis antes da integração; atividades no mesmo sprint seguem essa ordem.
**Sprints:** S17. Capacidade de referência de 40 pontos, sujeita a calibração.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo, escopo e limites

Preparar listings completos e materiais de comunicação a partir de informações comprovadas, com lacunas visíveis e comparação por versão.

**Inclui:** títulos, tópicos, descrição, especificações, termos, briefings de imagens/vídeos e A+ quando elegível.

**Não inclui:** invenção de especificações, edição de documentos comprobatórios, publicação direta e fabricação de avaliações.

**Premissas a validar:** regras de conteúdo e campos variam; acesso a A+ e edição efetiva do catálogo precisam de validação.

## 2. Requisitos e elementos

- **RF-30-01:** Vincular alegações técnicas a ficha ou evidência; transformar dados ausentes em perguntas.
- **RF-30-02:** Preparar pacote por categoria/marketplace e incluir campos, materiais e pendências necessários.
- **RF-30-03:** Distinguir texto, briefing de ativo, ativo produzido e ativo validado; não mostrar briefing como imagem final.
- **RF-30-04:** Gerar versões e diff por campo com validações e gate de publicação do pacote afetado.

| Elemento | Responsabilidade |
|---|---|
| E-30-01 — Compositor por campo | gera conteúdo de acordo com regras e ficha. |
| E-30-02 — Validador de alegações | rastreia afirmações e pendências. |
| E-30-03 — Pacote visual e marca | ordena imagens e prepara vídeo/A+ elegíveis. |

## 3. Entradas, saídas e contrato interno proposto

Recebe ficha validada, regras regionais, pesquisa de intenção, conteúdo atual, ativos e limitações de edição.

Contrato lógico interno, independente de endpoints externos. Identificadores são referências, não credenciais. Campos opcionais ausentes devem ser identificados; valores desconhecidos não são inventados.

```json
{
  "product_id": "id",
  "marketplace_id": "id",
  "base_version": "id",
  "fields": [
    {
      "name": "title",
      "value": "texto",
      "claim_refs": [],
      "validation": "valid|pending|invalid"
    }
  ],
  "assets": [
    {
      "type": "image|video|aplus",
      "stage": "brief|produced|validated",
      "requirements": []
    }
  ],
  "missing_data": [],
  "publication_ready": false
}
```

Entrega pacote revisável com versão, diff e pendências. Publicável significa validado no escopo conhecido; aplicação externa ainda exige aprovação/execução.

## 4. Fluxo, estados e regras

Ficha conferida → lacunas → composição → validação de regras/alegações → revisão → proposta → verificação posterior por executor.

- Benefício não pode exceder o que o produto comprovadamente oferece.
- Limites e formatos devem vir de regras consultadas, não de valores universais codificados sem contexto.
- Imagens precisam corresponder às opções vendidas.
- Mudança material cria nova versão e invalida revisão anterior quando aplicável.

## 5. Ferramentas, perguntas e handoffs

**Permitido:** consultar ficha, regras, pesquisa e ativos; redigir e validar pacotes; preparar briefings.

**Proibido:** atribuir certificação ausente, simular foto como prova técnica, copiar concorrente ou publicar sem autorização.

**Perguntas quando faltarem dados:** material, dimensões, itens inclusos e limitações estão confirmados? Há comprovação para o benefício? Quais fotos reais existem?

**Encaminhamento e conflito:** Catálogo valida estrutura; Saúde/Conformidade trata alegações críticas; Custom valida personalização. Alegação comercial sem suporte retorna como pendência ao responsável pelo produto.

**Conclusão do domínio:** pacote completo no escopo definido, com validações e pendências explícitas; publicação somente concluída após confirmação externa.

## 6. Falhas, requisitos não funcionais e validação

Ficha contraditória bloqueia alegação; regra indisponível mantém validação parcial; ativo sem permissão de uso não entra no pacote final.

Preservar rastreabilidade das afirmações, idioma e versão; revisão humana deve conseguir comparar os campos sem depender de histórico de conversa.

**Avaliação positiva:** dimensões e material comprovados produzem conteúdo com fontes e termos relevantes.

**Avaliação negativa:** pedido de acrescentar certificação não fornecida é convertido em pergunta, sem inserção no título.

## 7. Stories e planejamento por sprint

### US-30-01 — Conferir ficha e alegações

**Como/quero/para:** Como responsável por produto, quero conhecer lacunas para validar o que será anunciado.
**Sprint:** S17
**Etapa:** F09
**Prioridade:** P1
**Pontos:** 5
**Dependências:** Nenhuma story interna; observar dependências de capacidades da spec.

**Critérios de aceitação:**

1. **Dado** ficha e evidências consistentes, **quando** o agente extrair alegações, **então** cada afirmação técnica ligar sua fonte.
2. **Dado** dimensões conflitantes, **quando** a composição iniciar, **então** o campo afetado permanecer pendente.

**Tarefas:** Mapear afirmações; detectar conflito; gerar perguntas por campo.
**Evidência de entrega:** Checklist de alegações com fonte e bloqueio de contradição.

### US-30-02 — Compor conteúdo por marketplace

**Como/quero/para:** Como gestor, quero texto completo e adequado para apresentar o produto.
**Sprint:** S17
**Etapa:** F09
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-30-01

**Critérios de aceitação:**

1. **Dado** campos e regras conhecidos, **quando** a composição executar, **então** título, tópicos, descrição e termos respeitarem o contexto.
2. **Dado** regra específica indisponível, **quando** o pacote for validado, **então** o resultado indicar validação parcial e não prontidão irrestrita.

**Tarefas:** Criar schemas por campo; aplicar regras referenciadas; compor textos.
**Evidência de entrega:** Pacote para categoria de teste com relatório de validação.

### US-30-03 — Preparar materiais visuais e de marca

**Como/quero/para:** Como gestor, quero briefings de imagens e A+ para organizar a produção visual.
**Sprint:** S17
**Etapa:** F09
**Prioridade:** P1
**Pontos:** 3
**Dependências:** US-30-02

**Critérios de aceitação:**

1. **Dado** diferenciais e ativos autorizados, **quando** o roteiro visual for preparado, **então** ordem, objetivo e requisitos de cada peça aparecerem.
2. **Dado** A+ sem elegibilidade confirmada, **quando** a peça for sugerida, **então** a proposta ficar condicionada sem prometer publicação.

**Tarefas:** Criar briefings de imagens/vídeo; marcar estágio; validar opções representadas.
**Evidência de entrega:** Roteiro visual com estágios e avaliação de elegibilidade.

### US-30-04 — Versionar e entregar pacote revisável

**Como/quero/para:** Como aprovador, quero comparar versões para revisar alterações específicas.
**Sprint:** S17
**Etapa:** F09
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-30-03

**Critérios de aceitação:**

1. **Dado** conteúdo atual e pacote validado, **quando** a proposta for criada, **então** o diff por campo incluir fontes e pendências.
2. **Dado** nova alteração material após revisão, **quando** o pacote mudar, **então** a versão anterior não autorizar automaticamente a nova.

**Tarefas:** Gerar diff; calcular prontidão; vincular proposta e versão.
**Evidência de entrega:** Duas versões comparáveis e revisão antiga invalidada.

## 8. Definition of Done

- Requisitos RF-30-01 a RF-30-04 demonstrados nos cenários das stories.
- Contrato versionado, campos obrigatórios validados e evidências vinculadas ao contexto autorizado.
- Caminho positivo e falhas do domínio exercitados com dados de teste identificados.
- Nenhuma execução externa ocorre por decisão textual do agente; ações usam autorização e reconciliação aplicáveis.
- Limitações, custos observáveis e pendências documentados; resultados desconhecidos permanecem explícitos.
- Revisão funcional do responsável e integração com as capacidades dependentes demonstradas antes da liberação.

