# Team Amazon — Backlog consolidado

**Status:** PLANEJADO. Gerado das specs; aceite e tarefas permanecem no documento de origem.

Pontos são estimativas relativas. Dependências listadas na tabela são entre stories; as capacidades entre specs estão no índice e no plano de sprints.

| Ordem | Story | Entrega | Spec | Etapa | Sprint | Prioridade | Pontos | Dependências explícitas |
|---|---|---|---|---|---|---|---|---|
| 1 | US-03-01 | Investigar viabilidade dos acessos críticos | [SPEC-03](../sdd/03-integracoes-importacao.md) | F00 | S00 | P0 | 5 | Nenhuma interna |
| 2 | US-01-01 | Estabelecer sessão e operação | [SPEC-01](../sdd/01-identidade-contexto.md) | F01 | S01 | P0 | 5 | Nenhuma interna |
| 3 | US-01-02 | Selecionar conta e marketplace | [SPEC-01](../sdd/01-identidade-contexto.md) | F01 | S01 | P0 | 3 | US-01-01 |
| 4 | US-01-03 | Separar competências por papel | [SPEC-01](../sdd/01-identidade-contexto.md) | F01 | S01 | P0 | 5 | US-01-01 |
| 5 | US-01-04 | Revogar acesso e revalidar trabalho | [SPEC-01](../sdd/01-identidade-contexto.md) | F01 | S01 | P0 | 5 | US-01-02, US-01-03 |
| 6 | US-02-01 | Separar produto, catálogo e oferta | [SPEC-02](../sdd/02-modelo-dados.md) | F01 | S01 | P0 | 5 | Nenhuma interna |
| 7 | US-02-02 | Relacionar investigação e decisão | [SPEC-02](../sdd/02-modelo-dados.md) | F01 | S01 | P0 | 5 | US-02-01 |
| 8 | US-02-03 | Versionar os quatro estados | [SPEC-02](../sdd/02-modelo-dados.md) | F01 | S01 | P0 | 5 | US-02-01, US-02-02 |
| 9 | US-02-04 | Preservar integridade e arquivamento | [SPEC-02](../sdd/02-modelo-dados.md) | F01 | S01 | P0 | 3 | US-02-02, US-02-03 |
| 10 | US-09-01 | Construir estrutura e rotas contextuais | [SPEC-09](../sdd/09-interface-elementos-navegacao.md) | F01 | S02 | P0 | 5 | Nenhuma interna |
| 11 | US-10-01 | Decidir arquitetura e proteger ambientes | [SPEC-10](../sdd/10-seguranca-observabilidade-operacao.md) | F01 | S02 | P0 | 5 | Nenhuma interna |
| 12 | US-39-01 | Renderizar contexto autorizado | [SPEC-39](../sdd/39-seletor-contexto.md) | F01 | S02 | P0 | 3 | Nenhuma interna |
| 13 | US-39-02 | Solicitar troca sem confirmação otimista | [SPEC-39](../sdd/39-seletor-contexto.md) | F01 | S02 | P0 | 3 | US-39-01 |
| 14 | US-03-02 | Conectar fonte e registrar cobertura | [SPEC-03](../sdd/03-integracoes-importacao.md) | F02 | S02 | P0 | 5 | US-03-01 |
| 15 | US-03-03 | Importar relatório com prévia | [SPEC-03](../sdd/03-integracoes-importacao.md) | F02 | S02 | P0 | 5 | US-03-01 |
| 16 | US-03-04 | Retomar sincronização e preservar completude | [SPEC-03](../sdd/03-integracoes-importacao.md) | F02 | S02 | P0 | 5 | US-03-02, US-03-03 |
| 17 | US-04-01 | Anexar e classificar evidência | [SPEC-04](../sdd/04-evidencias-arquivos-memoria.md) | F02 | S02 | P0 | 3 | Nenhuma interna |
| 18 | US-04-02 | Validar fatos e resolver contradições | [SPEC-04](../sdd/04-evidencias-arquivos-memoria.md) | F02 | S02 | P0 | 5 | US-04-01 |
| 19 | US-04-03 | Recuperar contexto com citações | [SPEC-04](../sdd/04-evidencias-arquivos-memoria.md) | F02 | S03 | P0 | 5 | US-04-01, US-04-02 |
| 20 | US-04-04 | Gerir validade e ciclo de ativos | [SPEC-04](../sdd/04-evidencias-arquivos-memoria.md) | F02 | S03 | P1 | 3 | US-04-01, US-04-02 |
| 21 | US-09-02 | Registrar contratos de indicadores e tabelas | [SPEC-09](../sdd/09-interface-elementos-navegacao.md) | F02 | S03 | P0 | 5 | US-09-01 |
| 22 | US-09-03 | Registrar contratos de revisão e ações | [SPEC-09](../sdd/09-interface-elementos-navegacao.md) | F02 | S03 | P0 | 5 | US-09-01 |
| 23 | US-09-04 | Validar acessibilidade e recuperação | [SPEC-09](../sdd/09-interface-elementos-navegacao.md) | F02 | S03 | P0 | 3 | US-09-01, US-09-02, US-09-03 |
| 24 | US-39-03 | Proteger rascunho e respostas concorrentes | [SPEC-39](../sdd/39-seletor-contexto.md) | F02 | S03 | P0 | 5 | US-39-02 |
| 25 | US-39-04 | Validar teclado e revogação | [SPEC-39](../sdd/39-seletor-contexto.md) | F02 | S03 | P0 | 3 | US-39-03 |
| 26 | US-40-01 | Definir valor e estados tipados | [SPEC-40](../sdd/40-indicador-metrica.md) | F02 | S03 | P0 | 3 | Nenhuma interna |
| 27 | US-40-02 | Exibir fonte e comparação compatível | [SPEC-40](../sdd/40-indicador-metrica.md) | F02 | S03 | P0 | 3 | US-40-01 |
| 28 | US-41-01 | Definir linhas, colunas e estados | [SPEC-41](../sdd/41-tabela-filtros-paginacao.md) | F02 | S03 | P0 | 3 | Nenhuma interna |
| 29 | US-41-02 | Aplicar filtros e ordenação | [SPEC-41](../sdd/41-tabela-filtros-paginacao.md) | F02 | S04 | P0 | 3 | US-41-01 |
| 30 | US-47-01 | Renderizar campos e validação acessível | [SPEC-47](../sdd/47-formulario-validado-anexos.md) | F02 | S04 | P0 | 3 | Nenhuma interna |
| 31 | US-47-02 | Anexar comprovação com progresso | [SPEC-47](../sdd/47-formulario-validado-anexos.md) | F02 | S04 | P0 | 3 | US-47-01 |
| 32 | US-11-01 | Salvar operação e progresso | [SPEC-11](../sdd/11-onboarding-entrevista.md) | F02 | S04 | P0 | 3 | Nenhuma interna |
| 33 | US-11-02 | Mapear fontes e produtos iniciais | [SPEC-11](../sdd/11-onboarding-entrevista.md) | F02 | S04 | P0 | 5 | US-11-01 |
| 34 | US-22-01 | Configurar fontes e importação inicial | [SPEC-22](../sdd/22-configuracoes-integracoes.md) | F02 | S04 | P0 | 5 | Nenhuma interna |
| 35 | US-05-01 | Definir dicionário de indicadores | [SPEC-05](../sdd/05-metricas-qualidade.md) | F03 | S04 | P0 | 3 | Nenhuma interna |
| 36 | US-05-02 | Preservar qualidade das séries | [SPEC-05](../sdd/05-metricas-qualidade.md) | F03 | S04 | P0 | 5 | US-05-01 |
| 37 | US-05-03 | Calcular indicadores rastreáveis | [SPEC-05](../sdd/05-metricas-qualidade.md) | F03 | S04 | P0 | 5 | US-05-01, US-05-02 |
| 38 | US-05-04 | Comparar períodos com ressalvas | [SPEC-05](../sdd/05-metricas-qualidade.md) | F03 | S04 | P0 | 5 | US-05-02, US-05-03 |
| 39 | US-06-01 | Abrir caso com hipótese e escopo | [SPEC-06](../sdd/06-casos-tarefas-workflow.md) | F03 | S05 | P0 | 3 | Nenhuma interna |
| 40 | US-06-02 | Distribuir tarefas e dependências | [SPEC-06](../sdd/06-casos-tarefas-workflow.md) | F03 | S05 | P0 | 5 | US-06-01 |
| 41 | US-06-03 | Exigir transições e verificação | [SPEC-06](../sdd/06-casos-tarefas-workflow.md) | F03 | S05 | P0 | 5 | US-06-01, US-06-02 |
| 42 | US-06-04 | Priorizar e tratar recorrência | [SPEC-06](../sdd/06-casos-tarefas-workflow.md) | F03 | S05 | P0 | 3 | US-06-02, US-06-03 |
| 43 | US-37-01 | Registrar fontes e contexto | [SPEC-37](../sdd/37-regras-conhecimento.md) | F03 | S05 | P0 | 3 | Nenhuma interna |
| 44 | US-37-02 | Validar aplicabilidade e contradições | [SPEC-37](../sdd/37-regras-conhecimento.md) | F03 | S05 | P0 | 5 | US-37-01 |
| 45 | US-37-03 | Recuperar conhecimento com evidência | [SPEC-37](../sdd/37-regras-conhecimento.md) | F03 | S05 | P0 | 5 | US-37-02 |
| 46 | US-37-04 | Atualizar e reavaliar dependências | [SPEC-37](../sdd/37-regras-conhecimento.md) | F03 | S05 | P1 | 5 | US-37-03, US-06-02 |
| 47 | US-42-01 | Exibir origem e revisão exatas | [SPEC-42](../sdd/42-visualizador-evidencias.md) | F03 | S05 | P0 | 3 | Nenhuma interna |
| 48 | US-42-02 | Apresentar conteúdo com segurança | [SPEC-42](../sdd/42-visualizador-evidencias.md) | F03 | S06 | P0 | 5 | US-42-01 |
| 49 | US-48-01 | Renderizar quadro e cartões contextualizados | [SPEC-48](../sdd/48-quadro-tarefas-dependencias.md) | F03 | S06 | P0 | 3 | Nenhuma interna |
| 50 | US-48-02 | Inspecionar dependências e impedimentos | [SPEC-48](../sdd/48-quadro-tarefas-dependencias.md) | F03 | S06 | P0 | 3 | US-48-01 |
| 51 | US-07-01 | Configurar e simular autonomia | [SPEC-07](../sdd/07-autorizacao-orcamentos.md) | F04 | S06 | P0 | 5 | Nenhuma interna |
| 52 | US-07-02 | Vincular aprovação à revisão | [SPEC-07](../sdd/07-autorizacao-orcamentos.md) | F04 | S06 | P0 | 5 | US-07-01 |
| 53 | US-07-03 | Reservar orçamento sob concorrência | [SPEC-07](../sdd/07-autorizacao-orcamentos.md) | F04 | S06 | P0 | 8 | US-07-01, US-07-02 |
| 54 | US-07-04 | Revogar regra e revalidar despacho | [SPEC-07](../sdd/07-autorizacao-orcamentos.md) | F04 | S06 | P0 | 3 | US-07-01, US-07-02, US-07-03 |
| 55 | US-10-02 | Instrumentar auditoria e limites de IA | [SPEC-10](../sdd/10-seguranca-observabilidade-operacao.md) | F04 | S06 | P0 | 5 | US-10-01 |
| 56 | US-08-01 | Despachar com pré-condições | [SPEC-08](../sdd/08-execucao-reconciliacao-pausa.md) | F04 | S07 | P0 | 8 | Nenhuma interna |
| 57 | US-26-01 | Registrar versões e contratos dos agentes | [SPEC-26](../sdd/26-runtime-agentes-ferramentas.md) | F04 | S07 | P0 | 3 | Nenhuma interna |
| 58 | US-26-02 | Restringir contexto e ferramentas | [SPEC-26](../sdd/26-runtime-agentes-ferramentas.md) | F04 | S07 | P0 | 8 | US-26-01 |
| 59 | US-26-03 | Controlar ciclos, custos e pausa | [SPEC-26](../sdd/26-runtime-agentes-ferramentas.md) | F04 | S07 | P0 | 5 | US-26-02 |
| 60 | US-26-04 | Validar saídas e avaliar robustez | [SPEC-26](../sdd/26-runtime-agentes-ferramentas.md) | F04 | S07 | P0 | 5 | US-26-03 |
| 61 | US-43-01 | Comparar mudanças tipadas | [SPEC-43](../sdd/43-comparador-versoes-decisao.md) | F04 | S07 | P0 | 3 | Nenhuma interna |
| 62 | US-44-01 | Renderizar eventos e ordenação estável | [SPEC-44](../sdd/44-linha-tempo-auditoria.md) | F04 | S07 | P0 | 3 | Nenhuma interna |
| 63 | US-44-02 | Filtrar e paginar sem perder contexto | [SPEC-44](../sdd/44-linha-tempo-auditoria.md) | F04 | S07 | P0 | 3 | US-44-01 |
| 64 | US-46-01 | Mostrar envelope e composição básica | [SPEC-46](../sdd/46-medidor-orcamento-exposicao.md) | F04 | S08 | P0 | 3 | Nenhuma interna |
| 65 | US-46-02 | Expor incerteza e mudança de política | [SPEC-46](../sdd/46-medidor-orcamento-exposicao.md) | F04 | S08 | P0 | 3 | US-46-01 |
| 66 | US-08-02 | Reconciliar timeout e aplicação parcial | [SPEC-08](../sdd/08-execucao-reconciliacao-pausa.md) | F05 | S08 | P0 | 8 | US-08-01 |
| 67 | US-08-03 | Pausar e acompanhar ações em voo | [SPEC-08](../sdd/08-execucao-reconciliacao-pausa.md) | F05 | S08 | P0 | 5 | US-08-01, US-08-02 |
| 68 | US-08-04 | Preparar compensação e fechar verificação | [SPEC-08](../sdd/08-execucao-reconciliacao-pausa.md) | F05 | S08 | P0 | 5 | US-08-02, US-08-03 |
| 69 | US-25-01 | Receber e contextualizar demandas | [SPEC-25](../sdd/25-orquestrador.md) | F05 | S08 | P0 | 5 | Nenhuma interna |
| 70 | US-25-02 | Planejar tarefas e dependências | [SPEC-25](../sdd/25-orquestrador.md) | F05 | S08 | P0 | 5 | US-25-01 |
| 71 | US-11-03 | Conduzir entrevista adaptativa | [SPEC-11](../sdd/11-onboarding-entrevista.md) | F05 | S08 | P0 | 5 | US-11-02 |
| 72 | US-11-04 | Revisar e iniciar diagnóstico | [SPEC-11](../sdd/11-onboarding-entrevista.md) | F05 | S09 | P0 | 3 | US-11-03 |
| 73 | US-23-01 | Mostrar conversa e contexto | [SPEC-23](../sdd/23-conversa-contextual.md) | F05 | S09 | P0 | 3 | Nenhuma interna |
| 74 | US-23-02 | Enviar pedidos com idempotência | [SPEC-23](../sdd/23-conversa-contextual.md) | F05 | S09 | P0 | 5 | US-23-01 |
| 75 | US-27-01 | Inventariar avisos e cobertura da conta | [SPEC-27](../sdd/27-saude-conta-conformidade.md) | F05 | S09 | P0 | 5 | Nenhuma interna |
| 76 | US-27-02 | Relacionar regras e documentação | [SPEC-27](../sdd/27-saude-conta-conformidade.md) | F05 | S09 | P0 | 5 | US-27-01 |
| 77 | US-28-01 | Mapear identidades e estados | [SPEC-28](../sdd/28-catalogo-integridade.md) | F05 | S09 | P0 | 5 | Nenhuma interna |
| 78 | US-28-02 | Validar atributos e restrições estruturais | [SPEC-28](../sdd/28-catalogo-integridade.md) | F05 | S09 | P0 | 5 | US-28-01 |
| 79 | US-35-01 | Verificar qualidade para análise | [SPEC-35](../sdd/35-inteligencia-experimentacao-agente.md) | F05 | S09 | P0 | 5 | Nenhuma interna |
| 80 | US-35-02 | Estabelecer linha de base | [SPEC-35](../sdd/35-inteligencia-experimentacao-agente.md) | F05 | S10 | P0 | 5 | US-35-01 |
| 81 | US-45-01 | Exibir pausa e ações em voo | [SPEC-45](../sdd/45-controle-pausa-retomada.md) | F05 | S10 | P0 | 3 | Nenhuma interna |
| 82 | US-45-02 | Solicitar pausa idempotente | [SPEC-45](../sdd/45-controle-pausa-retomada.md) | F05 | S10 | P0 | 5 | US-45-01 |
| 83 | US-25-03 | Resolver divergências e lacunas | [SPEC-25](../sdd/25-orquestrador.md) | F06 | S10 | P0 | 5 | US-25-02 |
| 84 | US-25-04 | Concluir com verificação e aprendizado | [SPEC-25](../sdd/25-orquestrador.md) | F06 | S10 | P0 | 3 | US-25-03 |
| 85 | US-27-03 | Preparar correção e escalonamento | [SPEC-27](../sdd/27-saude-conta-conformidade.md) | F06 | S10 | P0 | 3 | US-27-02 |
| 86 | US-27-04 | Verificar resolução e recorrência | [SPEC-27](../sdd/27-saude-conta-conformidade.md) | F06 | S10 | P0 | 3 | US-27-03 |
| 87 | US-28-03 | Escolher caminho de catálogo e variações | [SPEC-28](../sdd/28-catalogo-integridade.md) | F06 | S10 | P0 | 5 | US-28-02 |
| 88 | US-28-04 | Preparar correção e conferir resultado | [SPEC-28](../sdd/28-catalogo-integridade.md) | F06 | S10 | P0 | 5 | US-28-03 |
| 89 | US-35-03 | Avaliar mudanças e interferências | [SPEC-35](../sdd/35-inteligencia-experimentacao-agente.md) | F06 | S11 | P0 | 5 | US-35-02 |
| 90 | US-35-04 | Entregar síntese e próximo passo | [SPEC-35](../sdd/35-inteligencia-experimentacao-agente.md) | F06 | S11 | P0 | 3 | US-35-03 |
| 91 | US-40-03 | Integrar valores reais do domínio | [SPEC-40](../sdd/40-indicador-metrica.md) | F06 | S11 | P0 | 3 | US-40-02 |
| 92 | US-40-04 | Validar atualização e acessibilidade | [SPEC-40](../sdd/40-indicador-metrica.md) | F06 | S11 | P0 | 3 | US-40-03 |
| 93 | US-41-03 | Paginar sem misturar consultas | [SPEC-41](../sdd/41-tabela-filtros-paginacao.md) | F06 | S11 | P0 | 3 | US-41-02 |
| 94 | US-41-04 | Selecionar alcance e operar por teclado | [SPEC-41](../sdd/41-tabela-filtros-paginacao.md) | F06 | S11 | P0 | 5 | US-41-03 |
| 95 | US-42-03 | Integrar acesso e download | [SPEC-42](../sdd/42-visualizador-evidencias.md) | F06 | S11 | P0 | 3 | US-42-02 |
| 96 | US-42-04 | Tratar fonte indisponível e acessibilidade | [SPEC-42](../sdd/42-visualizador-evidencias.md) | F06 | S11 | P0 | 3 | US-42-03 |
| 97 | US-43-02 | Integrar proposta e fundamentos | [SPEC-43](../sdd/43-comparador-versoes-decisao.md) | F06 | S11 | P0 | 5 | US-43-01 |
| 98 | US-20-01 | Organizar fila de decisões | [SPEC-20](../sdd/20-central-aprovacoes.md) | F06 | S11 | P0 | 3 | Nenhuma interna |
| 99 | US-20-02 | Revisar antes e depois | [SPEC-20](../sdd/20-central-aprovacoes.md) | F06 | S12 | P0 | 5 | US-20-01 |
| 100 | US-45-03 | Retomar com revalidação explícita | [SPEC-45](../sdd/45-controle-pausa-retomada.md) | F06 | S12 | P0 | 3 | US-45-02 |
| 101 | US-45-04 | Tratar concorrência, acesso e teclado | [SPEC-45](../sdd/45-controle-pausa-retomada.md) | F06 | S12 | P0 | 3 | US-45-02, US-45-03 |
| 102 | US-12-01 | Exibir indicadores rastreáveis | [SPEC-12](../sdd/12-dashboard-visao-geral.md) | F06 | S12 | P0 | 5 | Nenhuma interna |
| 103 | US-12-02 | Priorizar problemas e decisões | [SPEC-12](../sdd/12-dashboard-visao-geral.md) | F06 | S12 | P0 | 3 | US-12-01 |
| 104 | US-47-03 | Salvar rascunho e resolver conflito | [SPEC-47](../sdd/47-formulario-validado-anexos.md) | F06 | S12 | P0 | 3 | US-47-02 |
| 105 | US-14-01 | Buscar e filtrar produtos | [SPEC-14](../sdd/14-produtos-dossie.md) | F06 | S12 | P0 | 3 | Nenhuma interna |
| 106 | US-14-02 | Exibir ficha e identificadores | [SPEC-14](../sdd/14-produtos-dossie.md) | F06 | S12 | P0 | 5 | US-14-01 |
| 107 | US-22-02 | Gerenciar usuários e escopos | [SPEC-22](../sdd/22-configuracoes-integracoes.md) | F06 | S12 | P0 | 3 | US-22-01 |
| 108 | US-48-03 | Solicitar transição e reatribuição | [SPEC-48](../sdd/48-quadro-tarefas-dependencias.md) | F06 | S12 | P0 | 5 | US-48-02 |
| 109 | US-13-01 | Abrir e localizar casos | [SPEC-13](../sdd/13-diagnosticos-caso.md) | F06 | S13 | P0 | 3 | Nenhuma interna |
| 110 | US-13-02 | Relacionar hipóteses e evidências | [SPEC-13](../sdd/13-diagnosticos-caso.md) | F06 | S13 | P0 | 5 | US-13-01 |
| 111 | US-19-01 | Mostrar papéis e trabalho atual | [SPEC-19](../sdd/19-equipe-tarefas.md) | F06 | S13 | P0 | 3 | Nenhuma interna |
| 112 | US-19-02 | Gerir fila e dependências | [SPEC-19](../sdd/19-equipe-tarefas.md) | F06 | S13 | P0 | 5 | US-19-01 |
| 113 | US-23-03 | Responder perguntas com fontes | [SPEC-23](../sdd/23-conversa-contextual.md) | F06 | S13 | P0 | 5 | US-23-02 |
| 114 | US-43-03 | Solicitar decisão versionada | [SPEC-43](../sdd/43-comparador-versoes-decisao.md) | F07 | S13 | P0 | 5 | US-43-02 |
| 115 | US-43-04 | Recuperar incerteza e validar teclado | [SPEC-43](../sdd/43-comparador-versoes-decisao.md) | F07 | S13 | P0 | 3 | US-43-03 |
| 116 | US-22-03 | Configurar autonomia e limites | [SPEC-22](../sdd/22-configuracoes-integracoes.md) | F07 | S13 | P0 | 5 | US-22-02 |
| 117 | US-44-03 | Abrir correlação e referências autorizadas | [SPEC-44](../sdd/44-linha-tempo-auditoria.md) | F07 | S13 | P0 | 3 | US-44-02 |
| 118 | US-44-04 | Atualizar mantendo foco e leitura | [SPEC-44](../sdd/44-linha-tempo-auditoria.md) | F07 | S13 | P0 | 2 | US-44-03 |
| 119 | US-12-03 | Acompanhar trabalho e resultados | [SPEC-12](../sdd/12-dashboard-visao-geral.md) | F07 | S14 | P0 | 3 | US-12-02 |
| 120 | US-12-04 | Tratar atraso e falha parcial | [SPEC-12](../sdd/12-dashboard-visao-geral.md) | F07 | S14 | P0 | 3 | US-12-03 |
| 121 | US-14-03 | Validar fatos com comprovações | [SPEC-14](../sdd/14-produtos-dossie.md) | F07 | S14 | P0 | 5 | US-14-02 |
| 122 | US-14-04 | Conectar plano, histórico e módulos | [SPEC-14](../sdd/14-produtos-dossie.md) | F07 | S14 | P0 | 3 | US-14-03 |
| 123 | US-20-03 | Registrar decisão versionada | [SPEC-20](../sdd/20-central-aprovacoes.md) | F07 | S14 | P0 | 5 | US-20-02 |
| 124 | US-20-04 | Acompanhar decisão e revogação | [SPEC-20](../sdd/20-central-aprovacoes.md) | F07 | S14 | P0 | 3 | US-20-03 |
| 125 | US-21-01 | Consultar histórico de trabalho | [SPEC-21](../sdd/21-relatorios-historico.md) | F07 | S14 | P0 | 3 | Nenhuma interna |
| 126 | US-21-02 | Emitir relatório operacional do MVP | [SPEC-21](../sdd/21-relatorios-historico.md) | F07 | S14 | P0 | 3 | US-21-01 |
| 127 | US-24-01 | Receber avisos internos relevantes | [SPEC-24](../sdd/24-notificacoes.md) | F07 | S14 | P0 | 3 | Nenhuma interna |
| 128 | US-24-02 | Agrupar e reconhecer notificações | [SPEC-24](../sdd/24-notificacoes.md) | F07 | S14 | P0 | 3 | US-24-01 |
| 129 | US-48-04 | Qualificar teclado e atualização concorrente | [SPEC-48](../sdd/48-quadro-tarefas-dependencias.md) | F07 | S14 | P0 | 3 | US-48-03 |
| 130 | US-13-03 | Acompanhar plano e bloqueios | [SPEC-13](../sdd/13-diagnosticos-caso.md) | F07 | S14 | P0 | 3 | US-13-02 |
| 131 | US-13-04 | Encerrar e reabrir com evidência | [SPEC-13](../sdd/13-diagnosticos-caso.md) | F07 | S15 | P0 | 3 | US-13-03 |
| 132 | US-19-03 | Consultar permissões e consumo | [SPEC-19](../sdd/19-equipe-tarefas.md) | F07 | S15 | P0 | 3 | US-19-02 |
| 133 | US-19-04 | Pausar sem perder ações em andamento | [SPEC-19](../sdd/19-equipe-tarefas.md) | F07 | S15 | P0 | 5 | US-19-03 |
| 134 | US-23-04 | Acompanhar trabalho e ações autorizadas | [SPEC-23](../sdd/23-conversa-contextual.md) | F07 | S15 | P0 | 3 | US-23-03, US-20-03 |
| 135 | US-29-01 | Construir mapa de intenções | [SPEC-29](../sdd/29-mercado-descoberta.md) | F08 | S15 | P1 | 5 | Nenhuma interna |
| 136 | US-29-02 | Comparar alternativas de mercado | [SPEC-29](../sdd/29-mercado-descoberta.md) | F08 | S15 | P1 | 5 | US-29-01 |
| 137 | US-29-03 | Priorizar oportunidades | [SPEC-29](../sdd/29-mercado-descoberta.md) | F08 | S15 | P1 | 3 | US-29-02 |
| 138 | US-29-04 | Entregar briefing e avaliar uso | [SPEC-29](../sdd/29-mercado-descoberta.md) | F08 | S15 | P1 | 3 | US-29-03 |
| 139 | US-32-01 | Diagnosticar compra e entrega | [SPEC-32](../sdd/32-oferta-estoque-logistica.md) | F08 | S15 | P1 | 5 | Nenhuma interna |
| 140 | US-32-02 | Mapear estoque e capacidade | [SPEC-32](../sdd/32-oferta-estoque-logistica.md) | F08 | S15 | P1 | 5 | US-32-01 |
| 141 | US-32-03 | Comparar alternativas logísticas | [SPEC-32](../sdd/32-oferta-estoque-logistica.md) | F08 | S16 | P1 | 5 | US-32-02 |
| 142 | US-32-04 | Emitir limites e verificar melhorias | [SPEC-32](../sdd/32-oferta-estoque-logistica.md) | F08 | S16 | P1 | 3 | US-32-03 |
| 143 | US-33-01 | Montar ficha econômica versionada | [SPEC-33](../sdd/33-financas-precificacao.md) | F08 | S16 | P1 | 5 | Nenhuma interna |
| 144 | US-33-02 | Calcular contribuição e indicadores | [SPEC-33](../sdd/33-financas-precificacao.md) | F08 | S16 | P1 | 5 | US-33-01 |
| 145 | US-33-03 | Simular preço, desconto e aquisição | [SPEC-33](../sdd/33-financas-precificacao.md) | F08 | S16 | P1 | 5 | US-33-02 |
| 146 | US-33-04 | Propor e revisar limites comerciais | [SPEC-33](../sdd/33-financas-precificacao.md) | F08 | S16 | P1 | 5 | US-33-03 |
| 147 | US-46-03 | Consumir limites econômicos validados | [SPEC-46](../sdd/46-medidor-orcamento-exposicao.md) | F08 | S16 | P1 | 3 | US-46-02 |
| 148 | US-18-01 | Consultar oferta e capacidade | [SPEC-18](../sdd/18-oferta-logistica-financas.md) | F08 | S16 | P1 | 5 | Nenhuma interna |
| 149 | US-18-02 | Compor modelo de custos | [SPEC-18](../sdd/18-oferta-logistica-financas.md) | F08 | S17 | P1 | 5 | US-18-01 |
| 150 | US-30-01 | Conferir ficha e alegações | [SPEC-30](../sdd/30-conteudo-conversao.md) | F09 | S17 | P1 | 5 | Nenhuma interna |
| 151 | US-30-02 | Compor conteúdo por marketplace | [SPEC-30](../sdd/30-conteudo-conversao.md) | F09 | S17 | P1 | 5 | US-30-01 |
| 152 | US-30-03 | Preparar materiais visuais e de marca | [SPEC-30](../sdd/30-conteudo-conversao.md) | F09 | S17 | P1 | 3 | US-30-02 |
| 153 | US-30-04 | Versionar e entregar pacote revisável | [SPEC-30](../sdd/30-conteudo-conversao.md) | F09 | S17 | P1 | 5 | US-30-03 |
| 154 | US-47-04 | Aplicar esquema contextual de listing | [SPEC-47](../sdd/47-formulario-validado-anexos.md) | F09 | S17 | P1 | 3 | US-47-03 |
| 155 | US-15-01 | Editar conteúdo com origem factual | [SPEC-15](../sdd/15-studio-listings.md) | F09 | S17 | P1 | 5 | Nenhuma interna |
| 156 | US-15-02 | Preparar ativos e variações | [SPEC-15](../sdd/15-studio-listings.md) | F09 | S17 | P1 | 5 | US-15-01 |
| 157 | US-18-03 | Comparar preço e logística | [SPEC-18](../sdd/18-oferta-logistica-financas.md) | F09 | S18 | P1 | 5 | US-18-02 |
| 158 | US-18-04 | Preparar mudança comercial controlada | [SPEC-18](../sdd/18-oferta-logistica-financas.md) | F09 | S18 | P1 | 3 | US-18-03 |
| 159 | US-15-03 | Comparar e submeter versão | [SPEC-15](../sdd/15-studio-listings.md) | F10 | S18 | P1 | 5 | US-15-02 |
| 160 | US-15-04 | Acompanhar publicação e confirmação | [SPEC-15](../sdd/15-studio-listings.md) | F10 | S18 | P1 | 5 | US-15-03 |
| 161 | US-31-01 | Avaliar necessidade e elegibilidade | [SPEC-31](../sdd/31-personalizacao-custom.md) | F11 | S18 | P1 | 5 | Nenhuma interna |
| 162 | US-31-02 | Desenhar opções e restrições | [SPEC-31](../sdd/31-personalizacao-custom.md) | F11 | S18 | P1 | 5 | US-31-01 |
| 163 | US-31-03 | Validar economia e atendimento | [SPEC-31](../sdd/31-personalizacao-custom.md) | F11 | S18 | P1 | 5 | US-31-02 |
| 164 | US-31-04 | Testar fluxo do comprador à produção | [SPEC-31](../sdd/31-personalizacao-custom.md) | F11 | S18 | P1 | 5 | US-31-03 |
| 165 | US-38-01 | Construir matriz contextual de programas | [SPEC-38](../sdd/38-programas-servicos-suporte.md) | F11 | S19 | P1 | 5 | Nenhuma interna |
| 166 | US-38-02 | Preparar parecer econômico e operacional | [SPEC-38](../sdd/38-programas-servicos-suporte.md) | F11 | S19 | P1 | 5 | US-38-01 |
| 167 | US-38-03 | Preparar e autorizar suporte | [SPEC-38](../sdd/38-programas-servicos-suporte.md) | F11 | S19 | P1 | 5 | US-38-02 |
| 168 | US-38-04 | Acompanhar implantação e respostas | [SPEC-38](../sdd/38-programas-servicos-suporte.md) | F11 | S19 | P1 | 5 | US-38-03 |
| 169 | US-17-01 | Avaliar necessidade e condições locais | [SPEC-17](../sdd/17-personalizacao-programas.md) | F11 | S19 | P1 | 3 | Nenhuma interna |
| 170 | US-17-02 | Configurar modelo de personalização | [SPEC-17](../sdd/17-personalizacao-programas.md) | F11 | S19 | P1 | 5 | US-17-01 |
| 171 | US-17-03 | Validar operação e economia | [SPEC-17](../sdd/17-personalizacao-programas.md) | F11 | S19 | P1 | 5 | US-17-02 |
| 172 | US-17-04 | Testar e verificar implantação | [SPEC-17](../sdd/17-personalizacao-programas.md) | F11 | S19 | P1 | 5 | US-17-03 |
| 173 | US-34-01 | Avaliar prontidão para aquisição | [SPEC-34](../sdd/34-ads-aquisicao.md) | F12 | S20 | P1 | 5 | Nenhuma interna |
| 174 | US-34-02 | Preparar campanha revisável | [SPEC-34](../sdd/34-ads-aquisicao.md) | F12 | S20 | P1 | 5 | US-34-01 |
| 175 | US-34-03 | Executar ajustes dentro de limites | [SPEC-34](../sdd/34-ads-aquisicao.md) | F12 | S20 | P1 | 8 | US-34-02 |
| 176 | US-34-04 | Avaliar entrega e resultado | [SPEC-34](../sdd/34-ads-aquisicao.md) | F12 | S20 | P1 | 5 | US-34-03 |
| 177 | US-46-04 | Acompanhar exposição contínua de Ads | [SPEC-46](../sdd/46-medidor-orcamento-exposicao.md) | F12 | S20 | P1 | 5 | US-46-03 |
| 178 | US-16-01 | Consultar campanhas e qualidade | [SPEC-16](../sdd/16-crescimento-campanhas.md) | F12 | S20 | P1 | 5 | Nenhuma interna |
| 179 | US-16-02 | Preparar teste limitado | [SPEC-16](../sdd/16-crescimento-campanhas.md) | F12 | S20 | P1 | 5 | US-16-01 |
| 180 | US-16-03 | Acompanhar gasto e ajustes | [SPEC-16](../sdd/16-crescimento-campanhas.md) | F12 | S21 | P1 | 5 | US-16-02 |
| 181 | US-36-01 | Preparar desenho de experimento | [SPEC-36](../sdd/36-experimentos-crescimento.md) | F13 | S21 | P1 | 5 | Nenhuma interna |
| 182 | US-36-02 | Vincular autorização e intervenção | [SPEC-36](../sdd/36-experimentos-crescimento.md) | F13 | S21 | P1 | 5 | US-36-01 |
| 183 | US-36-03 | Monitorar proteções e desvios | [SPEC-36](../sdd/36-experimentos-crescimento.md) | F13 | S21 | P1 | 5 | US-36-02 |
| 184 | US-36-04 | Avaliar e registrar decisão | [SPEC-36](../sdd/36-experimentos-crescimento.md) | F13 | S21 | P1 | 5 | US-36-03 |
| 185 | US-16-04 | Relacionar experimento e decisão | [SPEC-16](../sdd/16-crescimento-campanhas.md) | F13 | S21 | P1 | 5 | US-16-03 |
| 186 | US-21-03 | Comparar resultados e limitações | [SPEC-21](../sdd/21-relatorios-historico.md) | F14 | S21 | P1 | 5 | US-21-02 |
| 187 | US-21-04 | Exportar escopo autorizado | [SPEC-21](../sdd/21-relatorios-historico.md) | F14 | S21 | P1 | 3 | US-21-03 |
| 188 | US-24-03 | Configurar preferências e canais | [SPEC-24](../sdd/24-notificacoes.md) | F14 | S22 | P1 | 3 | US-24-02 |
| 189 | US-24-04 | Acompanhar entrega e acesso | [SPEC-24](../sdd/24-notificacoes.md) | F14 | S22 | P1 | 3 | US-24-03 |
| 190 | US-22-04 | Habilitar expansão entre contextos | [SPEC-22](../sdd/22-configuracoes-integracoes.md) | F15 | S22 | P1 | 5 | US-22-03 |
| 191 | US-10-03 | Qualificar isolamento e resposta a incidentes | [SPEC-10](../sdd/10-seguranca-observabilidade-operacao.md) | F16 | S22 | P0 | 5 | US-10-01, US-10-02 |
| 192 | US-10-04 | Ensaiar restauração e liberar piloto | [SPEC-10](../sdd/10-seguranca-observabilidade-operacao.md) | F17 | S22 | P0 | 5 | US-10-03 |

**Total:** 192 stories, 820 pontos preliminares.

Nenhuma story está marcada como concluída. Reestimar e dividir itens antes de assumir compromisso de capacidade.
