# SPEC-39 — Elemento seletor de conta e marketplace

**Status:** PLANEJADO — contrato proposto, sem componente implementado.
**Versão:** 1.0 — 8 de dezembro de 2026.
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 5, 16.3, 17, 24 e 28; [PRD](../prd.md), seções 8, 11, 12 e 15.
**Dependências de capacidade:** SPEC-01 e SPEC-09; não depende de páginas consumidoras..

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo, fronteira e reutilização

Manter explícito o contexto de leitura e ação. Solicitar troca e apresentar seleção somente após validação do consumidor, evitando confusão entre contas.

**Inclui:** Seleção autorizada, pesquisa, confirmação da troca, revisão de rascunho e tratamento de mudança assíncrona.
**Não inclui:** Autenticação, concessão de acesso, conversão monetária ou movimentação de uma proposta entre contas.

SPEC-09 mantém registro, tokens visuais e convenções do design system. Esta spec define o comportamento especializado do elemento. Páginas consumidoras adaptam seus dados e eventos sem duplicar a lógica fundamental. O servidor continua responsável por acesso e decisões.

## 2. Partes relevantes e requisitos

| Elemento | Responsabilidade |
|---|---|
| E-39-01 — Identidade atual | Conta e marketplace confirmados; moeda e fuso como metadados, sem reinterpretar dados antigos. |
| E-39-02 — Lista autorizada | Opções, pesquisa e indicação de disponibilidade; não exibir contas sem acesso. |
| E-39-03 — Transição | Seleção solicitada, estado pendente, motivo de bloqueio e retorno à seleção anterior. |

- **RF-39-01:** Não persistir seleção não confirmada como contexto ativo.
- **RF-39-02:** Uma opção removida por revogação exige contexto seguro ou estado sem acesso.
- **RF-39-03:** Troca invalida seleções incompatíveis; rascunho não pode ser reassociado silenciosamente.
- **RF-39-04:** Resposta antiga de troca não substitui intenção mais recente.

## 3. Contrato interno de composição

ContextSelectorProps = {activeContextId?, options:[{contextId,accountLabel,marketplaceLabel,currency,timezone,availability}], loading, pendingRequestId?, error?, disabledReason?, dirtyContext?}. O domínio SPEC-01 fornece opções autorizadas; labels nunca substituem IDs.

Eventos: contextChangeRequested({targetContextId,requestId,fromContextId}); dirtyContextDecision({requestId,choice:keep|discard|cancel}); contextPickerClosed. O consumidor responde com activeContextId confirmado ou erro; o elemento não emite contexto validado por iniciativa própria.

Props são imutáveis; eventos expressam intenção. Confirmação vem do consumidor, sem conceder autorização ou capacidade externa.

## 4. Estados, erros e acessibilidade

Estados: inicial sem contexto, carregando opções, pronto, sem opções autorizadas, troca pendente, bloqueado, acesso revogado e falha. Durante troca, distinguir visualmente contexto ativo e solicitado. Falha conserva a seleção anterior quando ainda autorizada.

Combobox com nome acessível, setas para opções e Enter para solicitar troca; Escape fecha sem trocar. Foco retorna ao acionador. Alteração confirmada é anunciada uma vez; rótulos completos permanecem acessíveis quando a versão visual for abreviada.

Falha não deve anunciar sucesso. Testar desktop e viewport estreito, sem esconder contexto ou ação essencial. Valores e rótulos devem ser localizáveis. Conteúdo não pode depender apenas de cor.

## 5. Stories e sprints

Pontos relativos e provisórios; sprints indicam ordem, sem datas. Dependências de capacidade precedem integração real. Um exemplo isolado usa dados de demonstração explicitamente identificados e não satisfaz aceite de uma conexão externa.

### US-39-01 — Renderizar contexto autorizado

**Sprint:** S02
**Etapa:** F01
**Prioridade:** P0
**Pontos:** 3
**Dependências:** Nenhuma story interna; observar capacidades declaradas.

Como gestor, quero identificar conta e marketplace ativos, para não confundir operações.

**Critérios de aceitação:**

1. Dado contexto válido, quando renderizo, então conta, marketplace e metadados pertencem ao mesmo ID confirmado.
2. Dado contexto desconhecido, quando renderizo, então aparece seleção necessária sem escolher a primeira conta silenciosamente.

**Tarefas:** Definir props, estados e exemplos isolados; integrar opções autorizadas.

**Evidência de entrega:** Catálogo com contexto ativo, sem seleção e lista vazia.

### US-39-02 — Solicitar troca sem confirmação otimista

**Sprint:** S02
**Etapa:** F01
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-39-01; observar capacidades declaradas.

Como gestor, quero aguardar confirmação da troca, para evitar ação em contexto errado.

**Critérios de aceitação:**

1. Dada segunda conta autorizada, quando seleciono, então evento contém origem, destino e requestId sem alterar ativo.
2. Dada falha de validação, quando o consumidor rejeita, então a conta anterior permanece ativa e o erro é informado.

**Tarefas:** Implementar evento, estado pendente e confirmação controlada.

**Evidência de entrega:** Harness registra intenção e confirmação, incluindo recusa do consumidor.

### US-39-03 — Proteger rascunho e respostas concorrentes

**Sprint:** S03
**Etapa:** F02
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-39-02; observar capacidades declaradas.

Como operador, quero tratar trabalho não salvo, para preservar conteúdo no contexto correto.

**Critérios de aceitação:**

1. Dado rascunho, quando peço troca, então posso cancelar ou manter seu vínculo original.
2. Dadas duas trocas concorrentes, quando a resposta antiga chega por último, então não substitui a intenção válida mais recente.

**Tarefas:** Definir guarda de rascunho, correlação e invalidação de seleções.

**Evidência de entrega:** Sequência A-B-C com retorno fora de ordem e rascunho preservado.

### US-39-04 — Validar teclado e revogação

**Sprint:** S03
**Etapa:** F02
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-39-03; observar capacidades declaradas.

Como usuário de teclado, quero operar o seletor com acesso atualizado, para manter navegação segura.

**Critérios de aceitação:**

1. Dada lista aberta, quando navego e confirmo por teclado, então evento correto é emitido e foco retorna.
2. Dado acesso ativo revogado, quando opções atualizam, então aparece estado sem acesso sem expor dados antigos.

**Tarefas:** Testar foco, anúncios, viewport estreito e revogação em runtime.

**Evidência de entrega:** Roteiro acessível e estado revogado demonstrados.

## 6. Validação e Definition of Done

Demonstrar as quatro stories sem efeitos externos, com teclado, foco, atualização assíncrona e isolamento. Registrar estados, eventos e resultados.

Aceite exige contrato documentado, comportamento determinístico para as mesmas props e estados de falha reproduzíveis. A integração com uma página é evidência adicional, sem transferir para este elemento a responsabilidade pelo fluxo de negócio completo.

**Premissas:** biblioteca de UI, tokens, volumes e atualização a validar.

