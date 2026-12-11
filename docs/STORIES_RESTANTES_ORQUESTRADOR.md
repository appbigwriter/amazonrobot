# Stories reservadas ao orquestrador principal

## Critério

Este documento é derivado de `_reversa_sdd/implementation/story_status.json`.

- Total do backlog: **192 stories**.
- Stories formalmente delegadas às outras IAs: **34**.
- Stories parciais reservadas ao orquestrador principal: **122**.
- Stories aceitas que não precisam de implementação: **36**.

As 34 delegadas são as 18 stories da frente de UI e as 16 stories da frente de especialistas de domínio. Use `[ ]` para pendente e `[x]` somente quando a story estiver aceita no ledger. A lista abaixo contém somente o que permanece sob minha responsabilidade.

## Integrações Amazon, execução externa e produção

### SPEC-03 — Fontes e sincronização Amazon

- [ ] **US-03-01** — Investigar viabilidade dos acessos críticos
- [ ] **US-03-02** — Conectar fonte e registrar cobertura
- [ ] **US-03-03** — Importar relatório com prévia
- [ ] **US-03-04** — Retomar sincronização e preservar completude

### SPEC-08 — Execução e reconciliação

- [ ] **US-08-01** — Despachar com pré-condições
- [ ] **US-08-02** — Reconciliar timeout e aplicação parcial
- [ ] **US-08-03** — Pausar e acompanhar ações em voo

### SPEC-10 — Operação e liberação

- [ ] **US-10-01** — Decidir arquitetura e proteger ambientes
- [ ] **US-10-04** — Ensaiar restauração e liberar piloto

### SPEC-15 — Listings e publicação

- [ ] **US-15-01** — Editar conteúdo com origem factual
- [ ] **US-15-02** — Preparar ativos e variações
- [ ] **US-15-03** — Comparar e submeter versão
- [ ] **US-15-04** — Acompanhar publicação e confirmação

### SPEC-16 — Amazon Ads

- [ ] **US-16-01** — Consultar campanhas e qualidade
- [ ] **US-16-02** — Preparar teste limitado
- [ ] **US-16-03** — Acompanhar gasto e ajustes
- [ ] **US-16-04** — Relacionar experimento e decisão

### SPEC-17 — Amazon Custom

- [ ] **US-17-01** — Avaliar necessidade e condições locais
- [ ] **US-17-02** — Configurar modelo de personalização
- [ ] **US-17-03** — Validar operação e economia
- [ ] **US-17-04** — Testar e verificar implantação

### SPEC-18 — Oferta, preço e logística comercial

- [ ] **US-18-01** — Consultar oferta e capacidade
- [ ] **US-18-02** — Compor modelo de custos
- [ ] **US-18-03** — Comparar preço e logística
- [ ] **US-18-04** — Preparar mudança comercial controlada

### SPEC-31 — Comprador e produção

- [ ] **US-31-01** — Avaliar necessidade e elegibilidade
- [ ] **US-31-02** — Desenhar opções e restrições
- [ ] **US-31-03** — Validar economia e atendimento
- [ ] **US-31-04** — Testar fluxo do comprador à produção

### SPEC-32 — Logística e capacidade

- [ ] **US-32-01** — Diagnosticar compra e entrega
- [ ] **US-32-02** — Mapear estoque e capacidade
- [ ] **US-32-03** — Comparar alternativas logísticas
- [ ] **US-32-04** — Emitir limites e verificar melhorias

### SPEC-34 — Aquisição e campanhas

- [ ] **US-34-01** — Avaliar prontidão para aquisição
- [ ] **US-34-02** — Preparar campanha revisável
- [ ] **US-34-03** — Executar ajustes dentro de limites
- [ ] **US-34-04** — Avaliar entrega e resultado

### SPEC-36 — Experimentos e intervenções

- [ ] **US-36-01** — Preparar desenho de experimento
- [ ] **US-36-02** — Vincular autorização e intervenção
- [ ] **US-36-03** — Monitorar proteções e desvios
- [ ] **US-36-04** — Avaliar e registrar decisão

### SPEC-38 — Programas e suporte

- [ ] **US-38-01** — Construir matriz contextual de programas
- [ ] **US-38-02** — Preparar parecer econômico e operacional
- [ ] **US-38-03** — Preparar e autorizar suporte
- [ ] **US-38-04** — Acompanhar implantação e respostas

### SPEC-46 — Economia e exposição Ads

- [ ] **US-46-01** — Mostrar envelope e composição básica
- [ ] **US-46-02** — Expor incerteza e mudança de política
- [ ] **US-46-03** — Consumir limites econômicos validados
- [ ] **US-46-04** — Acompanhar exposição contínua de Ads

## Núcleo de produto, operação e governança

### SPEC-11 — Onboarding e diagnóstico

- [ ] **US-11-01** — Salvar operação e progresso
- [ ] **US-11-02** — Mapear fontes e produtos iniciais
- [ ] **US-11-03** — Conduzir entrevista adaptativa
- [ ] **US-11-04** — Revisar e iniciar diagnóstico

### SPEC-12 — Dashboard e priorização

- [ ] **US-12-01** — Exibir indicadores rastreáveis
- [ ] **US-12-02** — Priorizar problemas e decisões
- [ ] **US-12-03** — Acompanhar trabalho e resultados
- [ ] **US-12-04** — Tratar atraso e falha parcial

### SPEC-13 — Casos

- [ ] **US-13-01** — Abrir e localizar casos
- [ ] **US-13-02** — Relacionar hipóteses e evidências
- [ ] **US-13-03** — Acompanhar plano e bloqueios
- [ ] **US-13-04** — Encerrar e reabrir com evidência

### SPEC-14 — Produtos e módulos

- [ ] **US-14-01** — Buscar e filtrar produtos
- [ ] **US-14-02** — Exibir ficha e identificadores
- [ ] **US-14-03** — Validar fatos com comprovações
- [ ] **US-14-04** — Conectar plano, histórico e módulos

### SPEC-19 — Equipe e fila

- [ ] **US-19-01** — Mostrar papéis e trabalho atual
- [ ] **US-19-02** — Gerir fila e dependências
- [ ] **US-19-03** — Consultar permissões e consumo
- [ ] **US-19-04** — Pausar sem perder ações em andamento

### SPEC-20 — Decisões

- [ ] **US-20-01** — Organizar fila de decisões
- [ ] **US-20-03** — Registrar decisão versionada

### SPEC-21 — Histórico e relatórios

- [ ] **US-21-01** — Consultar histórico de trabalho
- [ ] **US-21-02** — Emitir relatório operacional do MVP
- [ ] **US-21-03** — Comparar resultados e limitações

### SPEC-22 — Configuração e autorização

- [ ] **US-22-01** — Configurar fontes e importação inicial
- [ ] **US-22-02** — Gerenciar usuários e escopos
- [ ] **US-22-03** — Configurar autonomia e limites
- [ ] **US-22-04** — Habilitar expansão entre contextos

### SPEC-23 — Conversa contextual

- [ ] **US-23-01** — Mostrar conversa e contexto
- [ ] **US-23-02** — Enviar pedidos com idempotência
- [ ] **US-23-03** — Responder perguntas com fontes
- [ ] **US-23-04** — Acompanhar trabalho e ações autorizadas

### SPEC-24 — Notificações

- [ ] **US-24-01** — Receber avisos internos relevantes
- [ ] **US-24-02** — Agrupar e reconhecer notificações
- [ ] **US-24-03** — Configurar preferências e canais
- [ ] **US-24-04** — Acompanhar entrega e acesso

### SPEC-25 — Orquestrador

- [ ] **US-25-01** — Receber e contextualizar demandas
- [ ] **US-25-02** — Planejar tarefas e dependências
- [ ] **US-25-03** — Resolver divergências e lacunas
- [ ] **US-25-04** — Concluir com verificação e aprendizado

### SPEC-26 — Runtime de agentes

- [ ] **US-26-01** — Registrar versões e contratos dos agentes
- [ ] **US-26-02** — Restringir contexto e ferramentas
- [ ] **US-26-03** — Controlar ciclos, custos e pausa
- [ ] **US-26-04** — Validar saídas e avaliar robustez

### SPEC-33 — Economia e finanças

- [ ] **US-33-01** — Montar ficha econômica versionada
- [ ] **US-33-02** — Calcular contribuição e indicadores
- [ ] **US-33-03** — Simular preço, desconto e aquisição
- [ ] **US-33-04** — Propor e revisar limites comerciais

### SPEC-35 — Análise e causalidade

- [ ] **US-35-01** — Verificar qualidade para análise
- [ ] **US-35-02** — Estabelecer linha de base
- [ ] **US-35-03** — Avaliar mudanças e interferências
- [ ] **US-35-04** — Entregar síntese e próximo passo

## Elementos ainda não delegados

- [ ] **US-39-04** — Validar teclado e revogação
- [ ] **US-40-03** — Integrar valores reais do domínio
- [ ] **US-40-04** — Validar atualização e acessibilidade
- [ ] **US-43-01** — Comparar mudanças tipadas
- [ ] **US-43-02** — Integrar proposta e fundamentos
- [ ] **US-43-03** — Solicitar decisão versionada
- [ ] **US-43-04** — Recuperar incerteza e validar teclado
- [ ] **US-44-04** — Atualizar mantendo foco e leitura
- [ ] **US-45-01** — Exibir pausa e ações em voo
- [ ] **US-45-02** — Solicitar pausa idempotente
- [ ] **US-45-03** — Retomar com revalidação explícita
- [ ] **US-45-04** — Tratar concorrência, acesso e teclado
- [ ] **US-47-01** — Renderizar campos e validação acessível
- [ ] **US-47-02** — Anexar comprovação com progresso
- [ ] **US-47-03** — Salvar rascunho e resolver conflito
- [ ] **US-47-04** — Aplicar esquema contextual de listing
- [ ] **US-48-01** — Renderizar quadro e cartões contextualizados
- [ ] **US-48-02** — Inspecionar dependências e impedimentos
- [ ] **US-48-03** — Solicitar transição e reatribuição
- [ ] **US-48-04** — Qualificar teclado e atualização concorrente

## Ordem de trabalho do orquestrador

1. Fechar pendências internas de governança, runtime e persistência.
2. Implementar contratos e reconciliação sem efeitos externos.
3. Integrar fontes reais de leitura Amazon e registrar cobertura.
4. Preparar propostas revisáveis para Listings, Pricing, Ads e Custom.
5. Executar validações externas somente com credenciais, autorização e evidência disponíveis.
6. Fazer homologação, backup/restore e aceite operacional.

Stories continuam `partial` até que os critérios externos ou humanos registrados no ledger sejam comprovados.

