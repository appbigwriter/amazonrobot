# SPEC-41 — Elemento tabela, filtros e paginação

**Status:** PLANEJADO — contrato proposto, sem componente implementado.
**Versão:** 1.0 — 8 de dezembro de 2026.
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 16.3, 18, 19, 20 e 26; [PRD](../prd.md), seções 8, 11, 12 e 15.
**Dependências de capacidade:** SPEC-09; contratos de identidade são recebidos por props, sem dependência de páginas..

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo, fronteira e reutilização

Padronizar consulta, ordenação e seleção de coleções sem exigir carregar a base inteira. A tabela preserva contexto, mostra alcance da seleção e emite intenções de consulta ou ação para consumidores autorizados.

**Inclui:** Colunas, filtros, ordenação, paginação por cursor, seleção e eventos de ações contextuais.
**Não inclui:** Pesquisar diretamente a Amazon, autorizar ações em massa ou presumir seleção de toda a base quando só a página foi carregada.

SPEC-09 mantém registro, tokens visuais e convenções do design system. Esta spec define o comportamento especializado do elemento. Páginas consumidoras adaptam seus dados e eventos sem duplicar a lógica fundamental. O servidor continua responsável por acesso e decisões.

## 2. Partes relevantes e requisitos

| Elemento | Responsabilidade |
|---|---|
| E-41-01 — Filtro | Campo, tipo, valor, operador permitido e validação acessível. |
| E-41-02 — Tabela | Colunas estáveis, linha por ID, status e ações com motivo de indisponibilidade. |
| E-41-03 — Pagina e seleção | Cursor, próximas/anteriores, seleção explícita e contagem do alcance. |

- **RF-41-01:** ID estável identifica linha; índice visual não serve como chave.
- **RF-41-02:** Mudar filtro, ordem ou contexto invalida cursor anterior e seleção incompatível.
- **RF-41-03:** Seleção padrão cobre IDs explícitos, sem incluir registros não carregados.
- **RF-41-04:** Respostas antigas não substituem a consulta atual; total desconhecido não é inventado.

## 3. Contrato interno de composição

DataTableProps = {contextId,queryVersion,columns,rows:[{id,cells,actions}],filters,sort,pageInfo:{nextCursor?,previousCursor?,hasMore,totalCount?},selectedIds,loading,error?,partial?,emptyReason?}. FilterDefinition define tipos e operadores permitidos.

Eventos: queryChanged({contextId,filters,sort,requestId}); pageRequested({cursor,queryVersion}); selectionChanged({ids,scope:explicit}); rowActionRequested({rowId,actionId,queryVersion}); bulkActionRequested({actionId,selectedIds,scope:explicit,queryVersion}). O consumidor valida consultas e ações no servidor.

Props são imutáveis; eventos expressam intenção. Confirmação vem do consumidor, sem conceder autorização ou capacidade externa.

## 4. Estados, erros e acessibilidade

Carregando preserva cabeçalhos e informa espera. Vazio distingue coleção sem registros e filtro sem resultado. Falha de página conserva dados anteriores como antigos, sem anexar linhas duplicadas. Parcial informa cobertura; acesso negado não revela contagem protegida.

Usar semântica de tabela com cabeçalhos e rótulos de ordenação. Checkboxes nomeiam linha e seleção parcial. Filtros e paginação operam por teclado; mudanças relevantes anunciam quantidade disponível. Em viewport estreito, oferecer acesso a todas as colunas e ações.

Falha não deve anunciar sucesso. Testar desktop e viewport estreito, sem esconder contexto ou ação essencial. Valores e rótulos devem ser localizáveis. Conteúdo não pode depender apenas de cor.

## 5. Stories e sprints

Pontos relativos e provisórios; sprints indicam ordem, sem datas. Dependências de capacidade precedem integração real. Um exemplo isolado usa dados de demonstração explicitamente identificados e não satisfaz aceite de uma conexão externa.

### US-41-01 — Definir linhas, colunas e estados

**Sprint:** S03
**Etapa:** F02
**Prioridade:** P0
**Pontos:** 3
**Dependências:** Nenhuma story interna; observar capacidades declaradas.

Como operador, quero ler coleções consistentemente, para identificar objetos e situações.

**Critérios de aceitação:**

1. Dadas linhas com IDs, quando renderizo, então valores e ações correspondem ao objeto correto.
2. Dadas duas linhas com mesmo ID, quando valido props, então o erro de contrato é identificado antes da seleção.

**Tarefas:** Definir schema de colunas, IDs e estados de lista.

**Evidência de entrega:** Catálogo com coleção vazia, parcial, erro e ID duplicado.

### US-41-02 — Aplicar filtros e ordenação

**Sprint:** S04
**Etapa:** F02
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-41-01; observar capacidades declaradas.

Como analista, quero alterar critérios de consulta, para localizar informação relevante.

**Critérios de aceitação:**

1. Dado filtro válido, quando aplico, então evento contém critérios normalizados e reinicia paginação.
2. Dado operador incompatível com o campo, quando aplico, então erro fica associado ao filtro sem disparar consulta.

**Tarefas:** Implementar editor tipado, eventos e ordenação controlada.

**Evidência de entrega:** Eventos conferidos com filtros válidos e operador inválido.

### US-41-03 — Paginar sem misturar consultas

**Sprint:** S11
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-41-02; observar capacidades declaradas.

Como operador, quero consultar páginas sucessivas, para trabalhar com base extensa.

**Critérios de aceitação:**

1. Dado cursor da consulta atual, quando avanço, então solicito próxima página sem alterar contexto.
2. Dada resposta da consulta anterior após trocar filtro, quando chega, então não substitui nem anexa linhas à consulta atual.

**Tarefas:** Integrar queryVersion, cursor e descarte de respostas antigas.

**Evidência de entrega:** Harness de concorrência com duas consultas e retorno fora de ordem.

### US-41-04 — Selecionar alcance e operar por teclado

**Sprint:** S11
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-41-03; observar capacidades declaradas.

Como gestor, quero entender exatamente os itens selecionados, para evitar ações em massa indevidas.

**Critérios de aceitação:**

1. Dados três IDs selecionados, quando solicito ação, então evento identifica esses IDs e contagem explícita.
2. Dada mudança de conta, quando contexto atualiza, então seleção antiga é removida sem ação externa.

**Tarefas:** Implementar seleção controlada, alcance, ações e navegação acessível.

**Evidência de entrega:** Seleção paginada com contexto trocado e roteiro completo por teclado.

## 6. Validação e Definition of Done

Demonstrar as quatro stories sem efeitos externos, com teclado, foco, atualização assíncrona e isolamento. Registrar estados, eventos e resultados.

Aceite exige contrato documentado, comportamento determinístico para as mesmas props e estados de falha reproduzíveis. A integração com uma página é evidência adicional, sem transferir para este elemento a responsabilidade pelo fluxo de negócio completo.

**Premissas:** biblioteca de UI, tokens, volumes e atualização a validar.

