# Aceite das stories

Status de execução do agente não equivale ao aceite da story. Testes locais não comprovam integração externa.
A coluna **O que falta** é a pendência registrada na auditoria para cada story não aceita; ela é a referência operacional para o próximo ciclo.

Total: 192 stories. Contagem: {'accepted': 36, 'partial': 156}

| Sprint | Story | Título | Aceite | O que falta |
|---|---|---|---|---|
| S00 | US-03-01 | Investigar viabilidade dos acessos críticos | partial | Read-only Listings Items and Catalog Items are verified in the configured Amazon context; Reports listing is verified when a report type is configured but currently returns waiting_data, Pricing is blocked by amazon_access_denied, and write permissions remain pending. |
| S01 | US-01-01 | Estabelecer sessão e operação | accepted | — |
| S01 | US-01-02 | Selecionar conta e marketplace | accepted | — |
| S01 | US-01-03 | Separar competências por papel | accepted | — |
| S01 | US-01-04 | Revogar acesso e revalidar trabalho | accepted | — |
| S01 | US-02-01 | Separar produto, catálogo e oferta | accepted | — |
| S01 | US-02-02 | Relacionar investigação e decisão | accepted | — |
| S01 | US-02-03 | Versionar os quatro estados | accepted | — |
| S01 | US-02-04 | Preservar integridade e arquivamento | accepted | — |
| S02 | US-09-01 | Construir estrutura e rotas contextuais | accepted | — |
| S02 | US-10-01 | Decidir arquitetura e proteger ambientes | partial | Incident qualification, production secret manager and restore gate need ops evidence. |
| S02 | US-39-01 | Renderizar contexto autorizado | partial | Browser concurrency, revocation and keyboard acceptance remain. |
| S02 | US-39-02 | Solicitar troca sem confirmação otimista | partial | Browser concurrency, revocation and keyboard acceptance remain. |
| S02 | US-03-02 | Conectar fonte e registrar cobertura | partial | Read-only Listings Items and Catalog source coverage are verified in the configured Amazon context; Pricing authorization and explicit write approval remain pending. |
| S02 | US-03-03 | Importar relatório com prévia | partial | A preview and official read path are implemented; a completed Amazon report with real rows is still required for source-coverage acceptance. |
| S02 | US-03-04 | Retomar sincronização e preservar completude | partial | Official cursor resume and checkpoint ordering are implemented; a production-like completed report run is still required for full acceptance. |
| S02 | US-04-01 | Anexar e classificar evidência | accepted | — |
| S02 | US-04-02 | Validar fatos e resolver contradições | accepted | — |
| S03 | US-04-03 | Recuperar contexto com citações | accepted | — |
| S03 | US-04-04 | Gerir validade e ciclo de ativos | accepted | — |
| S03 | US-09-02 | Registrar contratos de indicadores e tabelas | accepted | — |
| S03 | US-09-03 | Registrar contratos de revisão e ações | accepted | — |
| S03 | US-09-04 | Validar acessibilidade e recuperação | accepted | — |
| S03 | US-39-03 | Proteger rascunho e respostas concorrentes | partial | Browser concurrency, revocation and keyboard acceptance remain. |
| S03 | US-39-04 | Validar teclado e revogação | partial | Human NVDA/VoiceOver execution and signed revocation acceptance remain. |
| S03 | US-40-01 | Definir valor e estados tipados | partial | Browser accessibility and real-domain update acceptance remain. |
| S03 | US-40-02 | Exibir fonte e comparação compatível | partial | Browser accessibility and real-domain update acceptance remain. |
| S03 | US-41-01 | Definir linhas, colunas e estados | partial | Selection/filter/pagination behavior lacks browser and mutation acceptance. |
| S04 | US-41-02 | Aplicar filtros e ordenação | partial | Selection/filter/pagination behavior lacks browser and mutation acceptance. |
| S04 | US-47-01 | Renderizar campos e validação acessível | partial | Browser accessibility, server schema authority and real upload storage are pending. |
| S04 | US-47-02 | Anexar comprovação com progresso | partial | Browser accessibility, server schema authority and real upload storage are pending. |
| S04 | US-11-01 | Salvar operação e progresso | partial | Deployed browser verification and production identity/provider integration remain. |
| S04 | US-11-02 | Mapear fontes e produtos iniciais | partial | Real Amazon import/source connectors and deployed browser verification remain. |
| S04 | US-22-01 | Configurar fontes e importação inicial | partial | User/role administration, autonomy policies and browser verification remain. |
| S04 | US-05-01 | Definir dicionário de indicadores | accepted | — |
| S04 | US-05-02 | Preservar qualidade das séries | accepted | — |
| S04 | US-05-03 | Calcular indicadores rastreáveis | accepted | — |
| S04 | US-05-04 | Comparar períodos com ressalvas | accepted | — |
| S05 | US-06-01 | Abrir caso com hipótese e escopo | accepted | — |
| S05 | US-06-02 | Distribuir tarefas e dependências | accepted | — |
| S05 | US-06-03 | Exigir transições e verificação | accepted | — |
| S05 | US-06-04 | Priorizar e tratar recorrência | accepted | — |
| S05 | US-37-01 | Registrar fontes e contexto | accepted | — |
| S05 | US-37-02 | Validar aplicabilidade e contradições | accepted | — |
| S05 | US-37-03 | Recuperar conhecimento com evidência | accepted | — |
| S05 | US-37-04 | Atualizar e reavaliar dependências | accepted | — |
| S05 | US-42-01 | Exibir origem e revisão exatas | partial | Native browser download verification remains. |
| S06 | US-42-02 | Apresentar conteúdo com segurança | partial | Human screen-reader acceptance remains. |
| S06 | US-48-01 | Renderizar quadro e cartões contextualizados | partial | Browser drag alternative and server transition/reassignment UI are pending. |
| S06 | US-48-02 | Inspecionar dependências e impedimentos | partial | Browser drag alternative and server transition/reassignment UI are pending. |
| S06 | US-07-01 | Configurar e simular autonomia | accepted | — |
| S06 | US-07-02 | Vincular aprovação à revisão | accepted | — |
| S06 | US-07-03 | Reservar orçamento sob concorrência | accepted | — |
| S06 | US-07-04 | Revogar regra e revalidar despacho | accepted | — |
| S06 | US-10-02 | Instrumentar auditoria e limites de IA | accepted | — |
| S07 | US-08-01 | Despachar com pré-condições | partial | External dispatch, timeout reconciliation and action-in-flight tracking are pending. |
| S07 | US-26-01 | Registrar versões e contratos dos agentes | partial | external executor/reconciliation |
| S07 | US-26-02 | Restringir contexto e ferramentas | partial | external executor/reconciliation |
| S07 | US-26-03 | Controlar ciclos, custos e pausa | partial | external executor/reconciliation |
| S07 | US-26-04 | Validar saídas e avaliar robustez | partial | external executor/reconciliation |
| S07 | US-43-01 | Comparar mudanças tipadas | partial | Decision submission is not implemented; browser keyboard/recovery acceptance remains. |
| S07 | US-44-01 | Renderizar eventos e ordenação estável | partial | Browser focus/announcement behavior and human live-screen-reader validation remain. |
| S07 | US-44-02 | Filtrar e paginar sem perder contexto | partial | Browser focus/announcement behavior and human live-screen-reader validation remain. |
| S08 | US-46-01 | Mostrar envelope e composição básica | partial | Validated financial model and continuous Ads exposure are pending. |
| S08 | US-46-02 | Expor incerteza e mudança de política | partial | Validated financial model and continuous Ads exposure are pending. |
| S08 | US-08-02 | Reconciliar timeout e aplicação parcial | partial | Connector-specific external dispatch remains separately gated; execution state and timeout reconciliation are persisted. |
| S08 | US-08-03 | Pausar e acompanhar ações em voo | partial | Connector-specific external cancellation remains intentionally unclaimed. |
| S08 | US-08-04 | Preparar compensação e fechar verificação | accepted | — |
| S08 | US-25-01 | Receber e contextualizar demandas | partial | remote specialist dispatch |
| S08 | US-25-02 | Planejar tarefas e dependências | partial | remote specialist dispatch |
| S08 | US-11-03 | Conduzir entrevista adaptativa | partial | A production LLM/provider configuration and human interview acceptance remain. |
| S09 | US-11-04 | Revisar e iniciar diagnóstico | partial | Full deployed-browser acceptance and external Amazon data readback remain. |
| S09 | US-23-01 | Mostrar conversa e contexto | partial | Conversation shell and request idempotency are connected; full source-backed answers and action tracking remain. |
| S09 | US-23-02 | Enviar pedidos com idempotência | partial | Conversation shell and request idempotency are connected; full source-backed answers and action tracking remain. |
| S09 | US-27-01 | Inventariar avisos e cobertura da conta | partial | live account notice connector (Seller Central/SP-API) to replace fixture and assisted notices · authorized support send and response capture · human functional review of correction plans |
| S09 | US-27-02 | Relacionar regras e documentação | partial | live account notice connector (Seller Central/SP-API) to replace fixture and assisted notices · authorized support send and response capture · human functional review of correction plans |
| S09 | US-28-01 | Mapear identidades e estados | partial | Amazon category schema and contribution rights for the configured marketplace · real catalog readback and rejection capture after authorized submission · human functional review of identity and path decisions |
| S09 | US-28-02 | Validar atributos e restrições estruturais | partial | Amazon category schema and contribution rights for the configured marketplace · real catalog readback and rejection capture after authorized submission · human functional review of identity and path decisions |
| S09 | US-35-01 | Verificar qualidade para análise | partial | statistical/causal analysis on live series |
| S10 | US-35-02 | Estabelecer linha de base | partial | statistical/causal analysis on live series |
| S10 | US-45-01 | Exibir pausa e ações em voo | partial | Browser keyboard announcements and external in-flight reconciliation are pending. |
| S10 | US-45-02 | Solicitar pausa idempotente | partial | Browser keyboard announcements and external in-flight reconciliation are pending. |
| S10 | US-25-03 | Resolver divergências e lacunas | partial | remote specialist dispatch |
| S10 | US-25-04 | Concluir com verificação e aprendizado | partial | remote specialist dispatch |
| S10 | US-27-03 | Preparar correção e escalonamento | partial | live account notice connector (Seller Central/SP-API) to replace fixture and assisted notices · authorized support send and response capture · human functional review of correction plans |
| S10 | US-27-04 | Verificar resolução e recorrência | partial | live account notice connector (Seller Central/SP-API) to replace fixture and assisted notices · authorized support send and response capture · human functional review of correction plans |
| S10 | US-28-03 | Escolher caminho de catálogo e variações | partial | Amazon category schema and contribution rights for the configured marketplace · real catalog readback and rejection capture after authorized submission · human functional review of identity and path decisions |
| S10 | US-28-04 | Preparar correção e conferir resultado | partial | Amazon category schema and contribution rights for the configured marketplace · real catalog readback and rejection capture after authorized submission · human functional review of identity and path decisions |
| S11 | US-35-03 | Avaliar mudanças e interferências | partial | statistical/causal analysis on live series |
| S11 | US-35-04 | Entregar síntese e próximo passo | partial | statistical/causal analysis on live series |
| S11 | US-40-03 | Integrar valores reais do domínio | partial | Browser accessibility and real-domain update acceptance remain. |
| S11 | US-40-04 | Validar atualização e acessibilidade | partial | Human reader announcement, metric refresh and real-domain update acceptance remain. |
| S11 | US-41-03 | Paginar sem misturar consultas | partial | Selection/filter/pagination behavior lacks browser and mutation acceptance. |
| S11 | US-41-04 | Selecionar alcance e operar por teclado | partial | Selection/filter/pagination behavior lacks browser and mutation acceptance. |
| S11 | US-42-03 | Integrar acesso e download | partial | Human screen-reader acceptance remains. |
| S11 | US-42-04 | Tratar fonte indisponível e acessibilidade | partial | Human screen-reader acceptance remains. |
| S11 | US-43-02 | Integrar proposta e fundamentos | partial | Decision submission is not implemented; browser keyboard/recovery acceptance remains. |
| S11 | US-20-01 | Organizar fila de decisões | partial | Browser acceptance and end-to-end evidence of the decision flow remain. |
| S12 | US-20-02 | Revisar antes e depois | partial | Browser acceptance remains. |
| S12 | US-45-03 | Retomar com revalidação explícita | partial | Browser keyboard announcements and external in-flight reconciliation are pending. |
| S12 | US-45-04 | Tratar concorrência, acesso e teclado | partial | Browser keyboard announcements and external in-flight reconciliation are pending. |
| S12 | US-12-01 | Exibir indicadores rastreáveis | partial | Server-backed acceptance and browser verification of dashboard update/partial failure remain. |
| S12 | US-12-02 | Priorizar problemas e decisões | partial | Server-backed acceptance and browser verification of dashboard update/partial failure remain. |
| S12 | US-47-03 | Salvar rascunho e resolver conflito | partial | Browser accessibility, server schema authority and real upload storage are pending. |
| S12 | US-14-01 | Buscar e filtrar produtos | partial | Product plan/history/module linkage and browser verification remain. |
| S12 | US-14-02 | Exibir ficha e identificadores | partial | Product plan/history/module linkage and browser verification remain. |
| S12 | US-22-02 | Gerenciar usuários e escopos | partial | Real user/role administration endpoint and browser verification remain. |
| S12 | US-48-03 | Solicitar transição e reatribuição | partial | Browser drag alternative and server transition/reassignment UI are pending. |
| S13 | US-13-01 | Abrir e localizar casos | partial | Server-side object-id filtering, full pagination and browser verification remain. |
| S13 | US-13-02 | Relacionar hipóteses e evidências | partial | Browser evidence of the persisted case lifecycle and human verification flow remains. |
| S13 | US-19-01 | Mostrar papéis e trabalho atual | partial | Only a read-only queue is present; reassignment, permissions and pause controls remain. |
| S13 | US-19-02 | Gerir fila e dependências | partial | Only a read-only queue is present; reassignment, permissions and pause controls remain. |
| S13 | US-23-03 | Responder perguntas com fontes | partial | Conversation shell and request idempotency are connected; full source-backed answers and action tracking remain. |
| S13 | US-43-03 | Solicitar decisão versionada | partial | Server response, audit/revocation and browser keyboard/recovery acceptance remain. |
| S13 | US-43-04 | Recuperar incerteza e validar teclado | partial | Server reconciliation and browser keyboard/recovery acceptance remain. |
| S13 | US-22-03 | Configurar autonomia e limites | partial | Browser verification and production policy ownership/approval lifecycle remain. |
| S13 | US-44-03 | Abrir correlação e referências autorizadas | accepted | — |
| S13 | US-44-04 | Atualizar mantendo foco e leitura | partial | Human NVDA/VoiceOver confirmation of live-region announcements and focus after refresh remains. |
| S14 | US-12-03 | Acompanhar trabalho e resultados | partial | Server-backed acceptance and browser verification of dashboard update/partial failure remain. |
| S14 | US-12-04 | Tratar atraso e falha parcial | partial | Server-backed acceptance and browser verification of dashboard update/partial failure remain. |
| S14 | US-14-03 | Validar fatos com comprovações | partial | Product plan/history/module linkage and browser verification remain. |
| S14 | US-14-04 | Conectar plano, histórico e módulos | partial | Full browser execution against the deployed API and external module reconciliation remain. |
| S14 | US-20-03 | Registrar decisão versionada | partial | Browser acceptance remains; server-side role and payload checks are authoritative. |
| S14 | US-20-04 | Acompanhar decisão e revogação | partial | Browser verification remains. |
| S14 | US-21-01 | Consultar histórico de trabalho | partial | Generated operational report and browser verification remain. |
| S14 | US-21-02 | Emitir relatório operacional do MVP | partial | Generated comparative report and browser verification remain. |
| S14 | US-24-01 | Receber avisos internos relevantes | partial | Advanced grouping, delivery/access tracking, external channel delivery and browser verification remain. |
| S14 | US-24-02 | Agrupar e reconhecer notificações | partial | Advanced delivery/access tracking, external channel delivery and browser verification remain. |
| S14 | US-48-04 | Qualificar teclado e atualização concorrente | partial | Browser drag alternative and server transition/reassignment UI are pending. |
| S14 | US-13-03 | Acompanhar plano e bloqueios | partial | Dependency timeline and browser verification remain. |
| S15 | US-13-04 | Encerrar e reabrir com evidência | partial | Reopening/timeline audit are implemented; browser verification remains. |
| S15 | US-19-03 | Consultar permissões e consumo | partial | Role administration, elevation denial evidence and browser verification remain. |
| S15 | US-19-04 | Pausar sem perder ações em andamento | partial | Browser acceptance and full pause/recovery evidence remain. |
| S15 | US-23-04 | Acompanhar trabalho e ações autorizadas | partial | Conversation shell and request idempotency are connected; full source-backed answers and action tracking remain. |
| S15 | US-29-01 | Construir mapa de intenções | partial | authorized market research source with measured search volume · live competitor observations with documented sampling · human functional review of briefings |
| S15 | US-29-02 | Comparar alternativas de mercado | partial | authorized market research source with measured search volume · live competitor observations with documented sampling · human functional review of briefings |
| S15 | US-29-03 | Priorizar oportunidades | partial | authorized market research source with measured search volume · live competitor observations with documented sampling · human functional review of briefings |
| S15 | US-29-04 | Entregar briefing e avaliar uso | partial | authorized market research source with measured search volume · live competitor observations with documented sampling · human functional review of briefings |
| S15 | US-32-01 | Diagnosticar compra e entrega | partial | live offer/freight/capacity confirmation |
| S15 | US-32-02 | Mapear estoque e capacidade | partial | live offer/freight/capacity confirmation |
| S16 | US-32-03 | Comparar alternativas logísticas | partial | live offer/freight/capacity confirmation |
| S16 | US-32-04 | Emitir limites e verificar melhorias | partial | live offer/freight/capacity confirmation |
| S16 | US-33-01 | Montar ficha econômica versionada | partial | connected financial data and persisted policy |
| S16 | US-33-02 | Calcular contribuição e indicadores | partial | connected financial data and persisted policy |
| S16 | US-33-03 | Simular preço, desconto e aquisição | partial | connected financial data and persisted policy |
| S16 | US-33-04 | Propor e revisar limites comerciais | partial | connected financial data and persisted policy |
| S16 | US-46-03 | Consumir limites econômicos validados | partial | Production financial-model sources and Amazon-side reconciliation are still required. |
| S16 | US-18-01 | Consultar oferta e capacidade | partial | Live catalog/offer ingestion from Amazon remains required for production readiness. |
| S17 | US-18-02 | Compor modelo de custos | partial | Production cost-model sources and verified marketplace fees remain pending. |
| S17 | US-30-01 | Conferir ficha e alegações | partial | official listing schema validation and authorized publication · visual asset production and A+ eligibility confirmation · human functional review of content packages |
| S17 | US-30-02 | Compor conteúdo por marketplace | partial | official listing schema validation and authorized publication · visual asset production and A+ eligibility confirmation · human functional review of content packages |
| S17 | US-30-03 | Preparar materiais visuais e de marca | partial | official listing schema validation and authorized publication · visual asset production and A+ eligibility confirmation · human functional review of content packages |
| S17 | US-30-04 | Versionar e entregar pacote revisável | partial | official listing schema validation and authorized publication · visual asset production and A+ eligibility confirmation · human functional review of content packages |
| S17 | US-47-04 | Aplicar esquema contextual de listing | partial | Browser accessibility, server schema authority and real upload storage are pending. |
| S17 | US-15-01 | Editar conteúdo com origem factual | partial | Version submission/publication/confirmation are intentionally unavailable. |
| S17 | US-15-02 | Preparar ativos e variações | partial | Version submission/publication/confirmation are intentionally unavailable. |
| S18 | US-18-03 | Comparar preço e logística | partial | Real Amazon fee, fulfillment and offer snapshots are still required. |
| S18 | US-18-04 | Preparar mudança comercial controlada | partial | Authorized Amazon-side price mutation and readback reconciliation remain pending. |
| S18 | US-15-03 | Comparar e submeter versão | partial | Production SP-API credentials and real Amazon approval/reconciliation remain required. |
| S18 | US-15-04 | Acompanhar publicação e confirmação | partial | Confirmation still depends on Amazon readback and human acceptance of the external result. |
| S18 | US-31-01 | Avaliar necessidade e elegibilidade | partial | buyer-to-production execution |
| S18 | US-31-02 | Desenhar opções e restrições | partial | buyer-to-production execution |
| S18 | US-31-03 | Validar economia e atendimento | partial | buyer-to-production execution |
| S18 | US-31-04 | Testar fluxo do comprador à produção | partial | buyer-to-production execution |
| S19 | US-38-01 | Construir matriz contextual de programas | partial | program enrollment/support send and response |
| S19 | US-38-02 | Preparar parecer econômico e operacional | partial | program enrollment/support send and response |
| S19 | US-38-03 | Preparar e autorizar suporte | partial | program enrollment/support send and response |
| S19 | US-38-04 | Acompanhar implantação e respostas | partial | program enrollment/support send and response |
| S19 | US-17-01 | Avaliar necessidade e condições locais | partial | Only read-only recommendation guidance is present; local program configuration, economics and rollout remain. |
| S19 | US-17-02 | Configurar modelo de personalização | partial | Amazon Custom program configuration and production activation still require external eligibility and authorization. |
| S19 | US-17-03 | Validar operação e economia | partial | Production cost validation and Amazon Custom-side economics remain external dependencies. |
| S19 | US-17-04 | Testar e verificar implantação | partial | A real Amazon Custom deployment and post-activation verification are still pending. |
| S20 | US-34-01 | Avaliar prontidão para aquisição | partial | campaign executor/reservation |
| S20 | US-34-02 | Preparar campanha revisável | partial | campaign executor/reservation |
| S20 | US-34-03 | Executar ajustes dentro de limites | partial | campaign executor/reservation |
| S20 | US-34-04 | Avaliar entrega e resultado | partial | campaign executor/reservation |
| S20 | US-46-04 | Acompanhar exposição contínua de Ads | partial | Continuous production ingestion from Amazon Ads and scheduled reconciliation remain pending. |
| S20 | US-16-01 | Consultar campanhas e qualidade | partial | Only read-only recommendation guidance is present; campaign setup, spend and experiment flows remain. |
| S20 | US-16-02 | Preparar teste limitado | partial | Real Amazon Ads campaign creation and external spend remain gated on credentials, policy and explicit authorization. |
| S21 | US-16-03 | Acompanhar gasto e ajustes | partial | Live Amazon Ads reconciliation and authorized budget mutation still require configured production credentials and policy. |
| S21 | US-36-01 | Preparar desenho de experimento | partial | intervention monitor and external pause |
| S21 | US-36-02 | Vincular autorização e intervenção | partial | intervention monitor and external pause |
| S21 | US-36-03 | Monitorar proteções e desvios | partial | intervention monitor and external pause |
| S21 | US-36-04 | Avaliar e registrar decisão | partial | intervention monitor and external pause |
| S21 | US-16-04 | Relacionar experimento e decisão | partial | Production experiment execution and Amazon-side result reconciliation remain pending. |
| S21 | US-21-03 | Comparar resultados e limitações | partial | Browser verification and a native end-to-end flow with persisted metric observations remain. |
| S21 | US-21-04 | Exportar escopo autorizado | partial | Native browser download verification remains. |
| S22 | US-24-03 | Configurar preferências e canais | partial | External delivery, advanced quiet-hours UX and browser verification remain. |
| S22 | US-24-04 | Acompanhar entrega e acesso | partial | Real external delivery and browser verification remain. |
| S22 | US-22-04 | Habilitar expansão entre contextos | partial | Administrative multi-context enablement and browser verification remain. |
| S22 | US-10-03 | Qualificar isolamento e resposta a incidentes | accepted | — |
| S22 | US-10-04 | Ensaiar restauração e liberar piloto | partial | A production-like homologation dump containing dossiers/history and measured RPO/RTO are still required before pilot release. |
