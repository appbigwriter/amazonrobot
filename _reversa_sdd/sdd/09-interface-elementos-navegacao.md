# SPEC-09 — Interface compartilhada, elementos e navegação

**Status:** 🟡 PLANEJADO — especificação para implementação futura.  
**Versão:** 1.0 · **Data:** 8 de dezembro de 2026.  
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 16, 17, 18, 22, 23 e 25.  
**Dependências de capacidade:** SPEC-01.  
**Responsável de produto:** gestor da operação; responsável técnico a designar.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## Objetivo e resultado esperado

Criar linguagem de interface consistente para o dashboard e suas páginas, com elementos reutilizáveis que comuniquem contexto, evidência, estado e ação. A UI distingue limitação dos dados de problema da operação.

## Escopo e limites

Estrutura da aplicação, navegação, filtros e componentes compartilhados. Fora: layout visual final de cada página e definição de métricas específicas.

Esta spec é a fundação e o registro do design system: shell, navegação, convenções, contratos e protótipos de estados. A implementação específica dos elementos relevantes é separada em SPEC-39 a SPEC-48: contexto, indicador, tabela/filtros, evidências, comparador/decisão, linha do tempo, pausa, orçamento, formulário/anexos e quadro de tarefas. Não contar a mesma implementação duas vezes. Os exemplos de F02 são fixtures de contrato; a integração real e o aceite completo pertencem à spec específica e à página consumidora.

Tecnologia, credenciais e limites numéricos não confirmados são premissas a validar. Os contratos abaixo são internos propostos, não endpoints oficiais da Amazon. Nenhuma conexão ou alteração externa foi realizada na elaboração desta spec.

## Elementos e requisitos funcionais

| Elemento | Nome | Comportamento |
|---|---|---|
| E-09-01 | Estrutura e navegação | Menu de oito áreas, seletor global de conta/marketplace, período explícito e acesso contextual ao Orquestrador. |
| E-09-02 | Elementos informativos | Cartão de indicador, marcador de fonte/atualização, tabela, filtros, badges e painel de evidência com detalhamento. |
| E-09-03 | Elementos de decisão | Comparador antes/depois, formulário validado, confirmação, ações por permissão, linha do tempo e controle de pausa. |

- **RF-09-01:** Componentes contemplam carregamento, vazio, falha, acesso negado e parcial conforme aplicável.
- **RF-09-02:** Indisponível não é representado como zero.
- **RF-09-03:** Ação desabilitada explica condição sem substituir validação do servidor.
- **RF-09-04:** Troca de contexto remove filtros incompatíveis.
- **RF-09-05:** Texto e ícone acompanham estado crítico; cor não é o único canal.
- **RF-09-06:** Datas/números/moedas seguem contexto e detalhamento preserva precisão.

## Contratos, entidades e estados

Contratos propostos: MetricCard recebe value?, quality_state, unit, source, period e refreshed_at. StatusBadge recebe domínio e estado com texto, não apenas cor. DiffViewer recebe revisões atual/proposta e campos. DataTable recebe paginação, filtros, ordenação e ação contextual. ActionButton recebe capability, pending e reason_disabled; servidor continua responsável pela autorização.

Comandos devem carregar correlação, contexto autorizado e versão quando houver alteração concorrente. Respostas separam resultado, avisos e impedimentos. Datas de observação, envio e confirmação são distintas; a UI não pode inferir sucesso externo a partir de um resultado local.

## Erros e requisitos não funcionais

Falha de rede mantém contexto e oferece recuperação segura. Sessão expirada solicita autenticação. Falha de bloco independente não apaga toda a página. Filtro inválido é explicado e pode ser limpo.

Acessibilidade proposta: teclado, foco visível, rótulos, contraste adequado e anúncios de atualizações relevantes. Referência formal de conformidade será validada no desenho visual. Testar desktop e viewport estreito sem perder controles críticos. Evitar detalhes de infraestrutura na jornada comercial, salvo quando afetarem decisão.

## Stories e alocação de sprint

Pontos são estimativas relativas preliminares, sem equivalência com horas ou compromisso de prazo. Dependências de capacidade precisam estar disponíveis antes do aceite da story, exceto spikes independentes. Dentro da mesma sprint, ordenar dependências antes de consumidoras.

### US-09-01 — Construir estrutura e rotas contextuais

**Sprint:** S02
**Etapa:** F01
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** Nenhuma.

Como gestor, quero navegar pelas oito áreas com contexto persistente para não misturar operações.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado contexto válido, quando navegar e voltar, então cabeçalho, seleção e links preservam escopo permitido.
- **Dado/Quando/Então — falha ou limite:** Dado link de produto de outra conta, quando abrir, então exige contexto autorizado ou nega sem misturar dados.

**Tarefas técnicas:** Definir rotas; menu e breadcrumbs; integrar seletor; tratar deep links e histórico de navegação.

**Evidência de entrega:** Mapa de rotas e demonstração entre áreas com troca de conta.

### US-09-02 — Registrar contratos de indicadores e tabelas

**Sprint:** S03
**Etapa:** F02
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-09-01.

Como analista, quero reconhecer origem e qualidade em toda página para interpretar dados corretamente.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado indicador parcial, quando renderizar, então mostra valor, aviso, fonte, período e atualização acessíveis.
- **Dado/Quando/Então — falha ou limite:** Dado valor ausente, quando renderizar, então aparece indisponível e não zero ou queda calculada.

**Tarefas técnicas:** Registrar contratos de MetricCard, ProvenanceBadge, DataTable e filtros; criar exemplos tipados de estados e tokens visuais. Implementações detalhadas estão em SPEC-40/41.

**Evidência de entrega:** Catálogo de contratos e protótipos com fixtures de zero, ausência, parcial, defasagem e erro; não representa integração com métricas reais.

### US-09-03 — Registrar contratos de revisão e ações

**Sprint:** S03
**Etapa:** F02
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-09-01.

Como aprovador, quero comparar campos e compreender ações disponíveis para revisar mudanças.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado título modificado, quando abrir comparador, então destaca antes/depois, revisão e evidências.
- **Dado/Quando/Então — falha ou limite:** Dado usuário sem competência ou proposta expirada, quando renderizar ação, então explica bloqueio e impede submit local.

**Tarefas técnicas:** Definir contratos/protótipos de comparador, formulário e confirmação; preservar pendências; usar fixtures de capabilities sem conceder acesso local. SPEC-43/47 implementam os elementos.

**Evidência de entrega:** Protótipos de revisão de listing e campanha com estados habilitado/bloqueado identificados como demonstração; aprovação real só após SPEC-07/43.

### US-09-04 — Validar acessibilidade e recuperação

**Sprint:** S03
**Etapa:** F02
**Prioridade:** P0  
**Pontos:** 3  
**Dependências:** US-09-01, US-09-02, US-09-03.

Como usuário de teclado, quero acessar controles e recuperar falhas para operar sem barreiras.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado modal de revisão, quando navegar por teclado, então foco entra, percorre controles e retorna ao originador ao fechar.
- **Dado/Quando/Então — falha ou limite:** Dada falha de um bloco, quando ocorrer, então mantém outros blocos e recuperação não dispara ação duplicada.

**Tarefas técnicas:** Testar teclado/leitor de tela; revisar contraste/rótulos; tratar estados e viewport estreito.

**Evidência de entrega:** Checklist com evidências de foco, estados e preservação de dados.

## Validação e Definition of Done

- Demonstrar sucesso e falha de cada story com dados de teste identificados.
- Conferir isolamento, permissões e ausência de exposição indevida nos contratos afetados.
- Verificar requisitos funcionais e vincular evidências às stories.
- Documentar configuração, limites, erros e dependências ainda não habilitadas.
- Não substituir pendência externa por dado fictício ou declaração de sucesso.
- Aceitar cada incremento somente após seus critérios; stories de releases futuras permanecem planejadas.
