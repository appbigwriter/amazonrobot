# SPEC-42 — Elemento visualizador de evidências

**Status:** PLANEJADO — contrato proposto, sem componente implementado.
**Versão:** 1.0 — 8 de dezembro de 2026.
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 4, 15, 19, 26 e 32; [PRD](../prd.md), seções 8, 11, 12 e 15.
**Dependências de capacidade:** SPEC-04 e SPEC-09; sem dependência das páginas que abrem o elemento..

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo, fronteira e reutilização

Permitir conferir a fonte exata usada em um achado, decisão ou indicador. O elemento preserva origem, revisão e limitações e não promove uma evidência a fato confirmado por estar sendo visualizada.

**Inclui:** Metadados, trecho referenciado, prévia segura, vínculos e solicitação de download autorizado.
**Não inclui:** Executar conteúdo de documento, autenticar material apenas pela prévia ou conceder acesso ao arquivo por URL fornecida pelo modelo.

SPEC-09 mantém registro, tokens visuais e convenções do design system. Esta spec define o comportamento especializado do elemento. Páginas consumidoras adaptam seus dados e eventos sem duplicar a lógica fundamental. O servidor continua responsável por acesso e decisões.

## 2. Partes relevantes e requisitos

| Elemento | Responsabilidade |
|---|---|
| E-42-01 — Proveniência | Fonte, autor conhecido, observação, coleta, período, contexto e classificação. |
| E-42-02 — Conteúdo | Trecho exato, página/localizador, versão e prévia segura de formato permitido. |
| E-42-03 — Vínculos e acesso | Objetos que referenciam a evidência, permissões, retenção e pedido de download. |

- **RF-42-01:** Uma referência aponta à revisão usada, não apenas ao arquivo mais recente.
- **RF-42-02:** Fonte inacessível preserva referência e ressalva, sem exibir resumo como leitura atual.
- **RF-42-03:** Arquivo em quarentena não é disponibilizado como comprovação.
- **RF-42-04:** Download requer autorização atual; link expirado não contorna o servidor.

## 3. Contrato interno de composição

EvidenceViewerProps = {evidenceId,revision,contextId,metadata:{source,observedAt,collectedAt,period?,classification},locator?,excerpt?,preview:{status,format,contentRef?},access:{canRead,canDownload,reason?},linkedObjects,loading,error?}. Conteúdo deve vir de adaptador autorizado.

Eventos: evidenceOpened({id,revision}); downloadRequested({id,revision,requestId}); linkedObjectRequested({objectRef}); revisionRequested({id,revision}). O consumidor obtém acesso temporário quando suportado; o componente não monta URLs privilegiadas.

Props são imutáveis; eventos expressam intenção. Confirmação vem do consumidor, sem conceder autorização ou capacidade externa.

## 4. Estados, erros e acessibilidade

Inicial, carregando metadados, carregando prévia, disponível, conteúdo parcial, fonte indisponível, formato não suportado, quarentena, versão retida/descartada e acesso negado. Falha de prévia não apaga metadados permitidos; motivo de bloqueio deve ser claro.

Título e origem identificam o painel. Trechos usam texto selecionável; prévia tem alternativa textual e navegação de páginas por teclado. Modal contém foco e o devolve ao originador; leitura de conteúdo longo não exige passar repetidamente pelos controles.

Falha não deve anunciar sucesso. Testar desktop e viewport estreito, sem esconder contexto ou ação essencial. Valores e rótulos devem ser localizáveis. Conteúdo não pode depender apenas de cor.

## 5. Stories e sprints

Pontos relativos e provisórios; sprints indicam ordem, sem datas. Dependências de capacidade precedem integração real. Um exemplo isolado usa dados de demonstração explicitamente identificados e não satisfaz aceite de uma conexão externa.

### US-42-01 — Exibir origem e revisão exatas

**Sprint:** S05
**Etapa:** F03
**Prioridade:** P0
**Pontos:** 3
**Dependências:** Nenhuma story interna; observar capacidades declaradas.

Como analista, quero conferir metadados da evidência, para rastrear uma conclusão.

**Critérios de aceitação:**

1. Dada referência à revisão v1, quando abro, então vejo sua origem, datas e classificação.
2. Dada v2 mais recente, quando abro referência v1, então não ocorre substituição silenciosa pela nova revisão.

**Tarefas:** Criar props, cabeçalho de proveniência e resolver localizadores.

**Evidência de entrega:** Duas revisões distintas abertas por referências específicas.

### US-42-02 — Apresentar conteúdo com segurança

**Sprint:** S06
**Etapa:** F03
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-42-01; observar capacidades declaradas.

Como gestor, quero ler trecho e documento permitido, para conferir o suporte da decisão.

**Critérios de aceitação:**

1. Dado arquivo permitido, quando carrego prévia, então trecho e página indicados ficam identificáveis.
2. Dado arquivo em quarentena, quando solicito prévia, então conteúdo permanece bloqueado sem executar instruções embutidas.

**Tarefas:** Criar adaptadores seguros, texto alternativo e estado de quarentena.

**Evidência de entrega:** Prévia válida, formato não suportado e conteúdo bloqueado demonstrados.

### US-42-03 — Integrar acesso e download

**Sprint:** S11
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-42-02; observar capacidades declaradas.

Como auditor, quero baixar somente evidências autorizadas, para revisar documentos corretamente.

**Critérios de aceitação:**

1. Dado acesso vigente, quando peço download, então evento identifica evidência/revisão e o servidor concede meio autorizado.
2. Dado acesso revogado antes de baixar, quando revalido, então download é negado sem expor arquivo.

**Tarefas:** Integrar autorização de download, expiração e eventos de auditoria.

**Evidência de entrega:** Download válido e recusa após revogação usando mesma referência.

### US-42-04 — Tratar fonte indisponível e acessibilidade

**Sprint:** S11
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-42-03; observar capacidades declaradas.

Como usuário de teclado, quero consultar limitações e vínculos, para entender o alcance da evidência.

**Critérios de aceitação:**

1. Dada fonte indisponível, quando abro, então vejo referência preservada e data da última observação.
2. Dado modal aberto, quando fecho por teclado, então foco retorna ao link que o abriu.

**Tarefas:** Implementar recuperação parcial, vínculos e foco/teclado.

**Evidência de entrega:** Painel com fonte ausente, metadados preservados e navegação acessível.

## 6. Validação e Definition of Done

Demonstrar as quatro stories sem efeitos externos, com teclado, foco, atualização assíncrona e isolamento. Registrar estados, eventos e resultados.

Aceite exige contrato documentado, comportamento determinístico para as mesmas props e estados de falha reproduzíveis. A integração com uma página é evidência adicional, sem transferir para este elemento a responsabilidade pelo fluxo de negócio completo.

**Premissas:** biblioteca de UI, tokens, volumes e atualização a validar.

