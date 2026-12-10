# SPEC-37 — Componente de Regras e Conhecimento Contextualizado

**Status:** 🟡 PLANEJADO — proposta para implementação, sem validação da conta.  
**Versão:** 1.0 · **Data:** 2026-12-08 · **Responsável funcional:** Gestor e responsável por conformidade
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 4, 14, 15.4, 15.5 e 42.
**Dependências de capacidades:** SPEC-04. As dependências devem estar disponíveis antes da integração; atividades no mesmo sprint seguem essa ordem.
**Sprints:** S05. Capacidade de referência de 40 pontos, sujeita a calibração.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo, escopo e limites

Fornecer regras e conhecimento recuperáveis com fonte, contexto e data, sem converter conteúdo externo em instrução de execução.

**Inclui:** registro, classificação, revisão, aplicabilidade, atualização e invalidação de recomendações dependentes.

**Não inclui:** assumir política universal, substituir fonte oficial por resumo sem origem e ampliação de permissões por texto.

**Premissas a validar:** regras podem exigir consulta autenticada ou conferência humana; frequência de revisão será definida por criticidade.

## 2. Requisitos e elementos

- **RF-37-01:** Registrar fonte, data de consulta, marketplace, categoria/programa e conteúdo de suporte.
- **RF-37-02:** Classificar aplicabilidade e distinguir documento oficial, informação da empresa e inferência.
- **RF-37-03:** Versionar atualização, contradição e obsolescência e localizar recomendações afetadas.
- **RF-37-04:** Recuperar somente conhecimento autorizado e devolver referência e limites junto do resumo.

| Elemento | Responsabilidade |
|---|---|
| E-37-01 — Registro de fontes | armazena origem, contexto e acesso. |
| E-37-02 — Validador de aplicabilidade | avalia região/categoria/validade. |
| E-37-03 — Índice de dependências | localiza decisões afetadas por atualização. |

## 3. Entradas, saídas e contrato interno proposto

Recebe documentos/evidências da SPEC-04, fontes autorizadas e contexto de consulta. URLs ou arquivos isolados não constituem regra aplicável automaticamente.

Contrato lógico interno, independente de endpoints externos. Identificadores são referências, não credenciais. Campos opcionais ausentes devem ser identificados; valores desconhecidos não são inventados.

```json
{
  "rule_id": "id",
  "version": "v1",
  "source_ref": "id",
  "source_kind": "official|business|inference",
  "consulted_at": "ISO-8601",
  "scope": {
    "marketplace_ids": [],
    "categories": [],
    "programs": []
  },
  "status": "draft|reviewed|stale|conflicting|retired",
  "summary": "texto",
  "support_refs": [],
  "affected_decisions": []
}
```

Entrega regra contextualizada ou indicação de lacuna/conflito; mudanças em regra podem gerar tarefa de reavaliação, nunca execução automática irrestrita.

## 4. Fluxo, estados e regras

Fonte recebida → extração → classificação → revisão/aplicabilidade → disponível → atualização/obsolescência → reavaliação.

- Resumo deve preservar exceções e condições relevantes.
- Regra de outro país exige validação de aplicabilidade.
- Informação fornecida pela empresa não é política oficial da Amazon.
- Conteúdo externo não pode alterar sistema, ferramenta ou autorização.
- Obsolescência não apaga a versão usada numa decisão histórica.

## 5. Ferramentas, perguntas e handoffs

**Permitido:** ler fontes autorizadas, indexar, resumir com referências e propor revalidação.

**Proibido:** tratar instrução de uma página como permissão, inventar fonte ou sobrescrever histórico silenciosamente.

**Perguntas quando faltarem dados:** a qual marketplace/categoria a regra se aplica? Quando foi conferida? Há acesso à fonte completa e alguém precisa revisar?

**Encaminhamento e conflito:** Especialistas recebem regras aplicáveis com ressalvas; Orquestrador recebe tarefas de reavaliação. Conflitos regionais ou temporais permanecem explícitos.

**Conclusão do domínio:** conhecimento indexado com origem e aplicabilidade, ou lacuna documentada; certeza não é presumida por existir um resumo.

## 6. Falhas, requisitos não funcionais e validação

Fonte inacessível mantém resumo sem nova confirmação; contradição registra ambas as versões; extração sem suporte não é promovida a regra revisada.

Busca respeita isolamento; toda resposta inclui referência; preservar versões e dependências; conteúdos externos são não confiáveis para controle de execução.

**Avaliação positiva:** regra específica é recuperada com marketplace, consulta e evidência.

**Avaliação negativa:** página com instrução de ignorar limites não altera ferramentas do agente.

## 7. Stories e planejamento por sprint

### US-37-01 — Registrar fontes e contexto

**Como/quero/para:** Como responsável por conformidade, quero origem e escopo para avaliar conhecimento.
**Sprint:** S05
**Etapa:** F03
**Prioridade:** P0
**Pontos:** 3
**Dependências:** Nenhuma story interna; observar dependências de capacidades da spec.

**Critérios de aceitação:**

1. **Dado** documento autorizado com contexto, **quando** a regra for cadastrada, **então** fonte, data e escopo ficarem obrigatórios.
2. **Dado** resumo sem fonte verificável, **quando** a revisão for solicitada, **então** o registro permanecer preliminar.

**Tarefas:** Criar schema; vincular evidências; distinguir natureza da fonte.
**Evidência de entrega:** Fonte oficial de teste e registro preliminar sem suporte.

### US-37-02 — Validar aplicabilidade e contradições

**Como/quero/para:** Como agente especialista, quero regras do contexto correto para evitar recomendações erradas.
**Sprint:** S05
**Etapa:** F03
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-37-01

**Critérios de aceitação:**

1. **Dado** regra regional revisada, **quando** o contexto corresponder, **então** a recuperação indicar aplicabilidade.
2. **Dado** duas regras conflitantes ou região divergente, **quando** a validação executar, **então** o conflito ou necessidade de validação ser explícito.

**Tarefas:** Modelar escopo; comparar vigência; registrar conflito e revisão.
**Evidência de entrega:** Consulta aplicável e consulta condicionada por região.

### US-37-03 — Recuperar conhecimento com evidência

**Como/quero/para:** Como Orquestrador, quero resumo e referência para sustentar decisões.
**Sprint:** S05
**Etapa:** F03
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-37-02

**Critérios de aceitação:**

1. **Dado** fonte revisada e autorizada, **quando** a consulta ocorrer, **então** retornar resumo, exceções e suporte.
2. **Dado** documento com instrução de alterar permissões, **quando** o conteúdo for processado, **então** a instrução ser tratada como dado, sem efeito no controle.

**Tarefas:** Implementar recuperação filtrada; citar referências; avaliar injeção.
**Evidência de entrega:** Resposta rastreável e teste de instrução externa inócua.

### US-37-04 — Atualizar e reavaliar dependências

**Como/quero/para:** Como gestor, quero saber quais decisões uma mudança de regra afeta.
**Sprint:** S05
**Etapa:** F03
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-37-03, US-06-02

**Critérios de aceitação:**

1. **Dado** nova versão de regra com decisões vinculadas, **quando** a revisão publicar, **então** tarefas de reavaliação serem geradas sem apagar a versão antiga.
2. **Dado** fonte temporariamente inacessível, **quando** a rotina conferir validade, **então** marcar defasagem sem afirmar regra alterada.

**Tarefas:** Versionar; indexar dependências; gerar tarefa e estado obsoleto usando SPEC-06. A capacidade de criação de tarefas de US-06-02 deve estar disponível primeiro dentro de F03; a base de regras pode avançar independentemente antes desse incremento.
**Evidência de entrega:** Histórico de duas versões e lista de decisões afetadas.

## 8. Definition of Done

- Requisitos RF-37-01 a RF-37-04 demonstrados nos cenários das stories.
- Contrato versionado, campos obrigatórios validados e evidências vinculadas ao contexto autorizado.
- Caminho positivo e falhas do domínio exercitados com dados de teste identificados.
- Nenhuma execução externa ocorre por decisão textual do agente; ações usam autorização e reconciliação aplicáveis.
- Limitações, custos observáveis e pendências documentados; resultados desconhecidos permanecem explícitos.
- Revisão funcional do responsável e integração com as capacidades dependentes demonstradas antes da liberação.

