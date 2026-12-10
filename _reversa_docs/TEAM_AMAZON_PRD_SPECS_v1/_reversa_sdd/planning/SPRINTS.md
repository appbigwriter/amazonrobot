# Team Amazon — Plano de sprints

**Status:** PLANEJADO — sequência proposta, sem datas de início ou compromisso de prazo.

## 1. Premissas de planejamento

O plano rebalanceado contém 23 sprints S00–S22. S00 é descoberta dedicada. As demais usam **capacidade hipotética máxima de 40 pontos por sprint**, sem velocidade medida nem compromisso de prazo. Cadência sugerida de duas semanas depende da equipe; não converter a sequência em prazo contratual.

F00–F17 identificam 18 etapas funcionais, preservadas nas narrativas das specs. Cada etapa pode atravessar mais de uma sprint; uma sprint pode terminar uma etapa e iniciar outra após suas dependências. A linha Sprint de cada story é a alocação vigente; a linha Etapa identifica seu objetivo funcional.

A distribuição respeita dependências explícitas e os incrementos de capacidade previstos até a etapa consumidora. A ordem no backlog e no schedule.json é topológica. Dentro da mesma sprint, executar provedor antes de consumidor; não presumir paralelismo quando houver dependência.

## 2. Visão geral

| Sprint | Objetivo | Stories | Pontos preliminares | Gate/saída |
|---|---|---|---|---|
| S00 — Viabilidade | Validar acessos, alternativas e escopo; não pressupor cobertura externa. | 1 | 5 | G0 parcial: matriz de capacidades e decisão dos próximos spikes. |
| S01 — Fundamentos | Construir identidade, dados, shell e base operacional. | 8 | 36 | Incremento parcial; aceitar stories sem antecipar o gate da etapa. |
| S02 — Fundamentos / Dados e entrada | Construir identidade, dados, shell e base operacional. Entregar importação, evidências, onboarding e conexões básicas. | 9 | 39 | G0/G1 parcial: ADRs e isolamento demonstrados. |
| S03 — Dados e entrada | Entregar importação, evidências, onboarding e conexões básicas. | 10 | 38 | Incremento parcial; aceitar stories sem antecipar o gate da etapa. |
| S04 — Dados e entrada / Medição e workflow | Entregar importação, evidências, onboarding e conexões básicas. Entregar métricas, casos, tarefas e regras contextualizadas. | 10 | 40 | G1 parcial: origem e contexto preservados. |
| S05 — Medição e workflow | Entregar métricas, casos, tarefas e regras contextualizadas. | 9 | 37 | Incremento parcial; aceitar stories sem antecipar o gate da etapa. |
| S06 — Medição e workflow / Controle e runtime | Entregar métricas, casos, tarefas e regras contextualizadas. Implementar autorização, limites, runtime e despacho controlado. | 8 | 37 | G1: dados rastreáveis e fluxo consistente. |
| S07 — Controle e runtime | Implementar autorização, limites, runtime e despacho controlado. | 8 | 38 | Incremento parcial; aceitar stories sem antecipar o gate da etapa. |
| S08 — Controle e runtime / Orquestração e diagnóstico | Implementar autorização, limites, runtime e despacho controlado. Integrar Orquestrador e especialistas iniciais, entrevista e reconciliação. | 8 | 39 | Controle negativo demonstrado antes de escrita externa. |
| S09 — Orquestração e diagnóstico | Integrar Orquestrador e especialistas iniciais, entrevista e reconciliação. | 8 | 36 | Incremento parcial; aceitar stories sem antecipar o gate da etapa. |
| S10 — Orquestração e diagnóstico / Central de comando | Integrar Orquestrador e especialistas iniciais, entrevista e reconciliação. Entregar páginas de operação, aprovações e controle da equipe. | 9 | 37 | Primeiro diagnóstico com fatos, hipóteses e lacunas. |
| S11 — Central de comando | Entregar páginas de operação, aprovações e controle da equipe. | 10 | 36 | Incremento parcial; aceitar stories sem antecipar o gate da etapa. |
| S12 — Central de comando | Entregar páginas de operação, aprovações e controle da equipe. | 10 | 38 | Incremento parcial; aceitar stories sem antecipar o gate da etapa. |
| S13 — Central de comando / Aceite do MVP | Entregar páginas de operação, aprovações e controle da equipe. Fechar caso completo, relatórios básicos e notificações internas. | 10 | 39 | Demonstração integrada com permissão e contexto. |
| S14 — Aceite do MVP | Fechar caso completo, relatórios básicos e notificações internas. | 12 | 40 | Incremento parcial; aceitar stories sem antecipar o gate da etapa. |
| S15 — Aceite do MVP / Preparação comercial | Fechar caso completo, relatórios básicos e notificações internas. Entregar Mercado, Logística, Finanças e visão operacional/econômica. | 10 | 40 | G2: correção ponta a ponta e baseline de isolamento, auditoria e restauração antes de dados reais. |
| S16 — Preparação comercial | Entregar Mercado, Logística, Finanças e visão operacional/econômica. | 8 | 36 | Incremento parcial; aceitar stories sem antecipar o gate da etapa. |
| S17 — Preparação comercial / Conteúdo e preparação | Entregar Mercado, Logística, Finanças e visão operacional/econômica. Entregar agente de Conteúdo e studio inicial de listing. | 8 | 36 | Custos, capacidade e posicionamento validados. |
| S18 — Conteúdo e preparação / Publicação e listing / Personalização e programas | Entregar agente de Conteúdo e studio inicial de listing. Concluir studio, validação e publicação/reconciliação de conteúdo. Entregar Custom, avaliações de programas e suporte autorizado. | 8 | 38 | Ficha, lacunas e proposta revisável sem fatos inventados. G3: listing fiel e estado verificado. |
| S19 — Personalização e programas | Entregar Custom, avaliações de programas e suporte autorizado. | 8 | 38 | Elegibilidade e fluxo local demonstrados no escopo. |
| S20 — Aquisição controlada | Entregar Ads e campanhas dentro de limites econômicos. | 7 | 38 | Incremento parcial; aceitar stories sem antecipar o gate da etapa. |
| S21 — Aquisição controlada / Experimentação / Aprendizado e comunicação | Entregar Ads e campanhas dentro de limites econômicos. Entregar desenho, acompanhamento e decisão de experimentos. Ampliar relatórios e notificações sem ruído ou vazamento. | 8 | 38 | G4: teste autorizado, entrega e contenção verificáveis. Resultado positivo, negativo ou inconclusivo rastreável. |
| S22 — Aprendizado e comunicação / Expansão de contexto / Qualificação operacional / Piloto e liberação | Ampliar relatórios e notificações sem ruído ou vazamento. Qualificar configuração de mais contas e acesso isolado. Conferir segurança, custos, observabilidade e recuperação. Demonstrar restauração, continuidade e critérios do piloto. | 5 | 21 | Decisão e resultado acessíveis ao gestor. Nenhuma mistura de dados, moedas ou permissões. Testes negativos e falhas de plataforma exercitados. G5: decisão humana de liberação com evidências. |

## 3. Etapas funcionais e contratos de capacidade

| Etapa | Tema | Sprints que a contêm |
|---|---|---|
| F00 | Viabilidade | S00 |
| F01 | Fundamentos | S01, S02 |
| F02 | Dados e entrada | S02, S03, S04 |
| F03 | Medição e workflow | S04, S05, S06 |
| F04 | Controle e runtime | S06, S07, S08 |
| F05 | Orquestração e diagnóstico | S08, S09, S10 |
| F06 | Central de comando | S10, S11, S12, S13 |
| F07 | Aceite do MVP | S13, S14, S15 |
| F08 | Preparação comercial | S15, S16, S17 |
| F09 | Conteúdo e preparação | S17, S18 |
| F10 | Publicação e listing | S18 |
| F11 | Personalização e programas | S18, S19 |
| F12 | Aquisição controlada | S20, S21 |
| F13 | Experimentação | S21 |
| F14 | Aprendizado e comunicação | S21, S22 |
| F15 | Expansão de contexto | S22 |
| F16 | Qualificação operacional | S22 |
| F17 | Piloto e liberação | S22 |

- F00: matriz de acesso. F01: identidade, modelo, base operacional/shell; arquitetura suficiente antes da implementação dependente.
- F02: conectores/importação → evidência → onboarding/configuração. F03: evidência → workflow/métricas/regras.
- F04: workflow → autorização → runtime/dispatcher de teste. F05 termina reconciliação/pausa; só então pode habilitar escrita real autorizada.
- F05: runtime → Orquestrador básico → Conta/Catálogo/Inteligência → entrevista/conversa. Fixtures de especialistas futuros são explicitadas.
- F06–F07: domínio → componentes → páginas → integração. O MVP só fecha com verificação e controle de autorização.
- F08: Mercado/Logística/Finanças. F09: Conteúdo e studio. F10: publicação e verificação.
- F11: Custom e programas → página; sem dependência circular entre os dois. F12: prontidão/economia/controle → Ads → campanhas. F13 acrescenta experimentos.
- SPEC-39 a SPEC-48: componentes independentes. Indicador em F02 usa fixtures até a medição F03; medidor F04 não presume Finanças F08/Ads F12.
- Antes de G2/final de F07: isolamento, segredos, auditoria desde F01, backup/restauração básica e barreira de despacho demonstrados. F16/F17 ampliam a qualificação.
- F14–F17: relatórios/comunicação, contexto, qualificação e expansão; não substituem testes dos releases anteriores.

## 4. Plano detalhado por sprint

### S00 — Viabilidade

**Objetivo:** Validar acessos, alternativas e escopo; não pressupor cobertura externa.

**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.

| Story | Entrega | Pontos | Fonte |
|---|---|---|---|
| US-03-01 | Investigar viabilidade dos acessos críticos | 5 | [SPEC-03](../sdd/03-integracoes-importacao.md) |

**Carga:** 1 stories / 5 pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.

**Saída e demonstração:** G0 parcial: matriz de capacidades e decisão dos próximos spikes. Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado.

### S01 — Fundamentos

**Objetivo:** Construir identidade, dados, shell e base operacional.

**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.

| Story | Entrega | Pontos | Fonte |
|---|---|---|---|
| US-01-01 | Estabelecer sessão e operação | 5 | [SPEC-01](../sdd/01-identidade-contexto.md) |
| US-01-02 | Selecionar conta e marketplace | 3 | [SPEC-01](../sdd/01-identidade-contexto.md) |
| US-01-03 | Separar competências por papel | 5 | [SPEC-01](../sdd/01-identidade-contexto.md) |
| US-01-04 | Revogar acesso e revalidar trabalho | 5 | [SPEC-01](../sdd/01-identidade-contexto.md) |
| US-02-01 | Separar produto, catálogo e oferta | 5 | [SPEC-02](../sdd/02-modelo-dados.md) |
| US-02-02 | Relacionar investigação e decisão | 5 | [SPEC-02](../sdd/02-modelo-dados.md) |
| US-02-03 | Versionar os quatro estados | 5 | [SPEC-02](../sdd/02-modelo-dados.md) |
| US-02-04 | Preservar integridade e arquivamento | 3 | [SPEC-02](../sdd/02-modelo-dados.md) |

**Carga:** 8 stories / 36 pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.

**Saída e demonstração:** Incremento parcial; aceitar stories sem antecipar o gate da etapa. Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado.

### S02 — Fundamentos / Dados e entrada

**Objetivo:** Construir identidade, dados, shell e base operacional. Entregar importação, evidências, onboarding e conexões básicas.

**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.

| Story | Entrega | Pontos | Fonte |
|---|---|---|---|
| US-09-01 | Construir estrutura e rotas contextuais | 5 | [SPEC-09](../sdd/09-interface-elementos-navegacao.md) |
| US-10-01 | Decidir arquitetura e proteger ambientes | 5 | [SPEC-10](../sdd/10-seguranca-observabilidade-operacao.md) |
| US-39-01 | Renderizar contexto autorizado | 3 | [SPEC-39](../sdd/39-seletor-contexto.md) |
| US-39-02 | Solicitar troca sem confirmação otimista | 3 | [SPEC-39](../sdd/39-seletor-contexto.md) |
| US-03-02 | Conectar fonte e registrar cobertura | 5 | [SPEC-03](../sdd/03-integracoes-importacao.md) |
| US-03-03 | Importar relatório com prévia | 5 | [SPEC-03](../sdd/03-integracoes-importacao.md) |
| US-03-04 | Retomar sincronização e preservar completude | 5 | [SPEC-03](../sdd/03-integracoes-importacao.md) |
| US-04-01 | Anexar e classificar evidência | 3 | [SPEC-04](../sdd/04-evidencias-arquivos-memoria.md) |
| US-04-02 | Validar fatos e resolver contradições | 5 | [SPEC-04](../sdd/04-evidencias-arquivos-memoria.md) |

**Carga:** 9 stories / 39 pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.

**Saída e demonstração:** G0/G1 parcial: ADRs e isolamento demonstrados. Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado.

### S03 — Dados e entrada

**Objetivo:** Entregar importação, evidências, onboarding e conexões básicas.

**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.

| Story | Entrega | Pontos | Fonte |
|---|---|---|---|
| US-04-03 | Recuperar contexto com citações | 5 | [SPEC-04](../sdd/04-evidencias-arquivos-memoria.md) |
| US-04-04 | Gerir validade e ciclo de ativos | 3 | [SPEC-04](../sdd/04-evidencias-arquivos-memoria.md) |
| US-09-02 | Registrar contratos de indicadores e tabelas | 5 | [SPEC-09](../sdd/09-interface-elementos-navegacao.md) |
| US-09-03 | Registrar contratos de revisão e ações | 5 | [SPEC-09](../sdd/09-interface-elementos-navegacao.md) |
| US-09-04 | Validar acessibilidade e recuperação | 3 | [SPEC-09](../sdd/09-interface-elementos-navegacao.md) |
| US-39-03 | Proteger rascunho e respostas concorrentes | 5 | [SPEC-39](../sdd/39-seletor-contexto.md) |
| US-39-04 | Validar teclado e revogação | 3 | [SPEC-39](../sdd/39-seletor-contexto.md) |
| US-40-01 | Definir valor e estados tipados | 3 | [SPEC-40](../sdd/40-indicador-metrica.md) |
| US-40-02 | Exibir fonte e comparação compatível | 3 | [SPEC-40](../sdd/40-indicador-metrica.md) |
| US-41-01 | Definir linhas, colunas e estados | 3 | [SPEC-41](../sdd/41-tabela-filtros-paginacao.md) |

**Carga:** 10 stories / 38 pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.

**Saída e demonstração:** Incremento parcial; aceitar stories sem antecipar o gate da etapa. Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado.

### S04 — Dados e entrada / Medição e workflow

**Objetivo:** Entregar importação, evidências, onboarding e conexões básicas. Entregar métricas, casos, tarefas e regras contextualizadas.

**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.

| Story | Entrega | Pontos | Fonte |
|---|---|---|---|
| US-41-02 | Aplicar filtros e ordenação | 3 | [SPEC-41](../sdd/41-tabela-filtros-paginacao.md) |
| US-47-01 | Renderizar campos e validação acessível | 3 | [SPEC-47](../sdd/47-formulario-validado-anexos.md) |
| US-47-02 | Anexar comprovação com progresso | 3 | [SPEC-47](../sdd/47-formulario-validado-anexos.md) |
| US-11-01 | Salvar operação e progresso | 3 | [SPEC-11](../sdd/11-onboarding-entrevista.md) |
| US-11-02 | Mapear fontes e produtos iniciais | 5 | [SPEC-11](../sdd/11-onboarding-entrevista.md) |
| US-22-01 | Configurar fontes e importação inicial | 5 | [SPEC-22](../sdd/22-configuracoes-integracoes.md) |
| US-05-01 | Definir dicionário de indicadores | 3 | [SPEC-05](../sdd/05-metricas-qualidade.md) |
| US-05-02 | Preservar qualidade das séries | 5 | [SPEC-05](../sdd/05-metricas-qualidade.md) |
| US-05-03 | Calcular indicadores rastreáveis | 5 | [SPEC-05](../sdd/05-metricas-qualidade.md) |
| US-05-04 | Comparar períodos com ressalvas | 5 | [SPEC-05](../sdd/05-metricas-qualidade.md) |

**Carga:** 10 stories / 40 pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.

**Saída e demonstração:** G1 parcial: origem e contexto preservados. Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado.

### S05 — Medição e workflow

**Objetivo:** Entregar métricas, casos, tarefas e regras contextualizadas.

**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.

| Story | Entrega | Pontos | Fonte |
|---|---|---|---|
| US-06-01 | Abrir caso com hipótese e escopo | 3 | [SPEC-06](../sdd/06-casos-tarefas-workflow.md) |
| US-06-02 | Distribuir tarefas e dependências | 5 | [SPEC-06](../sdd/06-casos-tarefas-workflow.md) |
| US-06-03 | Exigir transições e verificação | 5 | [SPEC-06](../sdd/06-casos-tarefas-workflow.md) |
| US-06-04 | Priorizar e tratar recorrência | 3 | [SPEC-06](../sdd/06-casos-tarefas-workflow.md) |
| US-37-01 | Registrar fontes e contexto | 3 | [SPEC-37](../sdd/37-regras-conhecimento.md) |
| US-37-02 | Validar aplicabilidade e contradições | 5 | [SPEC-37](../sdd/37-regras-conhecimento.md) |
| US-37-03 | Recuperar conhecimento com evidência | 5 | [SPEC-37](../sdd/37-regras-conhecimento.md) |
| US-37-04 | Atualizar e reavaliar dependências | 5 | [SPEC-37](../sdd/37-regras-conhecimento.md) |
| US-42-01 | Exibir origem e revisão exatas | 3 | [SPEC-42](../sdd/42-visualizador-evidencias.md) |

**Carga:** 9 stories / 37 pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.

**Saída e demonstração:** Incremento parcial; aceitar stories sem antecipar o gate da etapa. Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado.

### S06 — Medição e workflow / Controle e runtime

**Objetivo:** Entregar métricas, casos, tarefas e regras contextualizadas. Implementar autorização, limites, runtime e despacho controlado.

**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.

| Story | Entrega | Pontos | Fonte |
|---|---|---|---|
| US-42-02 | Apresentar conteúdo com segurança | 5 | [SPEC-42](../sdd/42-visualizador-evidencias.md) |
| US-48-01 | Renderizar quadro e cartões contextualizados | 3 | [SPEC-48](../sdd/48-quadro-tarefas-dependencias.md) |
| US-48-02 | Inspecionar dependências e impedimentos | 3 | [SPEC-48](../sdd/48-quadro-tarefas-dependencias.md) |
| US-07-01 | Configurar e simular autonomia | 5 | [SPEC-07](../sdd/07-autorizacao-orcamentos.md) |
| US-07-02 | Vincular aprovação à revisão | 5 | [SPEC-07](../sdd/07-autorizacao-orcamentos.md) |
| US-07-03 | Reservar orçamento sob concorrência | 8 | [SPEC-07](../sdd/07-autorizacao-orcamentos.md) |
| US-07-04 | Revogar regra e revalidar despacho | 3 | [SPEC-07](../sdd/07-autorizacao-orcamentos.md) |
| US-10-02 | Instrumentar auditoria e limites de IA | 5 | [SPEC-10](../sdd/10-seguranca-observabilidade-operacao.md) |

**Carga:** 8 stories / 37 pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.

**Saída e demonstração:** G1: dados rastreáveis e fluxo consistente. Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado.

### S07 — Controle e runtime

**Objetivo:** Implementar autorização, limites, runtime e despacho controlado.

**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.

| Story | Entrega | Pontos | Fonte |
|---|---|---|---|
| US-08-01 | Despachar com pré-condições | 8 | [SPEC-08](../sdd/08-execucao-reconciliacao-pausa.md) |
| US-26-01 | Registrar versões e contratos dos agentes | 3 | [SPEC-26](../sdd/26-runtime-agentes-ferramentas.md) |
| US-26-02 | Restringir contexto e ferramentas | 8 | [SPEC-26](../sdd/26-runtime-agentes-ferramentas.md) |
| US-26-03 | Controlar ciclos, custos e pausa | 5 | [SPEC-26](../sdd/26-runtime-agentes-ferramentas.md) |
| US-26-04 | Validar saídas e avaliar robustez | 5 | [SPEC-26](../sdd/26-runtime-agentes-ferramentas.md) |
| US-43-01 | Comparar mudanças tipadas | 3 | [SPEC-43](../sdd/43-comparador-versoes-decisao.md) |
| US-44-01 | Renderizar eventos e ordenação estável | 3 | [SPEC-44](../sdd/44-linha-tempo-auditoria.md) |
| US-44-02 | Filtrar e paginar sem perder contexto | 3 | [SPEC-44](../sdd/44-linha-tempo-auditoria.md) |

**Carga:** 8 stories / 38 pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.

**Saída e demonstração:** Incremento parcial; aceitar stories sem antecipar o gate da etapa. Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado.

### S08 — Controle e runtime / Orquestração e diagnóstico

**Objetivo:** Implementar autorização, limites, runtime e despacho controlado. Integrar Orquestrador e especialistas iniciais, entrevista e reconciliação.

**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.

| Story | Entrega | Pontos | Fonte |
|---|---|---|---|
| US-46-01 | Mostrar envelope e composição básica | 3 | [SPEC-46](../sdd/46-medidor-orcamento-exposicao.md) |
| US-46-02 | Expor incerteza e mudança de política | 3 | [SPEC-46](../sdd/46-medidor-orcamento-exposicao.md) |
| US-08-02 | Reconciliar timeout e aplicação parcial | 8 | [SPEC-08](../sdd/08-execucao-reconciliacao-pausa.md) |
| US-08-03 | Pausar e acompanhar ações em voo | 5 | [SPEC-08](../sdd/08-execucao-reconciliacao-pausa.md) |
| US-08-04 | Preparar compensação e fechar verificação | 5 | [SPEC-08](../sdd/08-execucao-reconciliacao-pausa.md) |
| US-25-01 | Receber e contextualizar demandas | 5 | [SPEC-25](../sdd/25-orquestrador.md) |
| US-25-02 | Planejar tarefas e dependências | 5 | [SPEC-25](../sdd/25-orquestrador.md) |
| US-11-03 | Conduzir entrevista adaptativa | 5 | [SPEC-11](../sdd/11-onboarding-entrevista.md) |

**Carga:** 8 stories / 39 pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.

**Saída e demonstração:** Controle negativo demonstrado antes de escrita externa. Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado.

### S09 — Orquestração e diagnóstico

**Objetivo:** Integrar Orquestrador e especialistas iniciais, entrevista e reconciliação.

**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.

| Story | Entrega | Pontos | Fonte |
|---|---|---|---|
| US-11-04 | Revisar e iniciar diagnóstico | 3 | [SPEC-11](../sdd/11-onboarding-entrevista.md) |
| US-23-01 | Mostrar conversa e contexto | 3 | [SPEC-23](../sdd/23-conversa-contextual.md) |
| US-23-02 | Enviar pedidos com idempotência | 5 | [SPEC-23](../sdd/23-conversa-contextual.md) |
| US-27-01 | Inventariar avisos e cobertura da conta | 5 | [SPEC-27](../sdd/27-saude-conta-conformidade.md) |
| US-27-02 | Relacionar regras e documentação | 5 | [SPEC-27](../sdd/27-saude-conta-conformidade.md) |
| US-28-01 | Mapear identidades e estados | 5 | [SPEC-28](../sdd/28-catalogo-integridade.md) |
| US-28-02 | Validar atributos e restrições estruturais | 5 | [SPEC-28](../sdd/28-catalogo-integridade.md) |
| US-35-01 | Verificar qualidade para análise | 5 | [SPEC-35](../sdd/35-inteligencia-experimentacao-agente.md) |

**Carga:** 8 stories / 36 pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.

**Saída e demonstração:** Incremento parcial; aceitar stories sem antecipar o gate da etapa. Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado.

### S10 — Orquestração e diagnóstico / Central de comando

**Objetivo:** Integrar Orquestrador e especialistas iniciais, entrevista e reconciliação. Entregar páginas de operação, aprovações e controle da equipe.

**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.

| Story | Entrega | Pontos | Fonte |
|---|---|---|---|
| US-35-02 | Estabelecer linha de base | 5 | [SPEC-35](../sdd/35-inteligencia-experimentacao-agente.md) |
| US-45-01 | Exibir pausa e ações em voo | 3 | [SPEC-45](../sdd/45-controle-pausa-retomada.md) |
| US-45-02 | Solicitar pausa idempotente | 5 | [SPEC-45](../sdd/45-controle-pausa-retomada.md) |
| US-25-03 | Resolver divergências e lacunas | 5 | [SPEC-25](../sdd/25-orquestrador.md) |
| US-25-04 | Concluir com verificação e aprendizado | 3 | [SPEC-25](../sdd/25-orquestrador.md) |
| US-27-03 | Preparar correção e escalonamento | 3 | [SPEC-27](../sdd/27-saude-conta-conformidade.md) |
| US-27-04 | Verificar resolução e recorrência | 3 | [SPEC-27](../sdd/27-saude-conta-conformidade.md) |
| US-28-03 | Escolher caminho de catálogo e variações | 5 | [SPEC-28](../sdd/28-catalogo-integridade.md) |
| US-28-04 | Preparar correção e conferir resultado | 5 | [SPEC-28](../sdd/28-catalogo-integridade.md) |

**Carga:** 9 stories / 37 pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.

**Saída e demonstração:** Primeiro diagnóstico com fatos, hipóteses e lacunas. Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado.

### S11 — Central de comando

**Objetivo:** Entregar páginas de operação, aprovações e controle da equipe.

**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.

| Story | Entrega | Pontos | Fonte |
|---|---|---|---|
| US-35-03 | Avaliar mudanças e interferências | 5 | [SPEC-35](../sdd/35-inteligencia-experimentacao-agente.md) |
| US-35-04 | Entregar síntese e próximo passo | 3 | [SPEC-35](../sdd/35-inteligencia-experimentacao-agente.md) |
| US-40-03 | Integrar valores reais do domínio | 3 | [SPEC-40](../sdd/40-indicador-metrica.md) |
| US-40-04 | Validar atualização e acessibilidade | 3 | [SPEC-40](../sdd/40-indicador-metrica.md) |
| US-41-03 | Paginar sem misturar consultas | 3 | [SPEC-41](../sdd/41-tabela-filtros-paginacao.md) |
| US-41-04 | Selecionar alcance e operar por teclado | 5 | [SPEC-41](../sdd/41-tabela-filtros-paginacao.md) |
| US-42-03 | Integrar acesso e download | 3 | [SPEC-42](../sdd/42-visualizador-evidencias.md) |
| US-42-04 | Tratar fonte indisponível e acessibilidade | 3 | [SPEC-42](../sdd/42-visualizador-evidencias.md) |
| US-43-02 | Integrar proposta e fundamentos | 5 | [SPEC-43](../sdd/43-comparador-versoes-decisao.md) |
| US-20-01 | Organizar fila de decisões | 3 | [SPEC-20](../sdd/20-central-aprovacoes.md) |

**Carga:** 10 stories / 36 pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.

**Saída e demonstração:** Incremento parcial; aceitar stories sem antecipar o gate da etapa. Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado.

### S12 — Central de comando

**Objetivo:** Entregar páginas de operação, aprovações e controle da equipe.

**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.

| Story | Entrega | Pontos | Fonte |
|---|---|---|---|
| US-20-02 | Revisar antes e depois | 5 | [SPEC-20](../sdd/20-central-aprovacoes.md) |
| US-45-03 | Retomar com revalidação explícita | 3 | [SPEC-45](../sdd/45-controle-pausa-retomada.md) |
| US-45-04 | Tratar concorrência, acesso e teclado | 3 | [SPEC-45](../sdd/45-controle-pausa-retomada.md) |
| US-12-01 | Exibir indicadores rastreáveis | 5 | [SPEC-12](../sdd/12-dashboard-visao-geral.md) |
| US-12-02 | Priorizar problemas e decisões | 3 | [SPEC-12](../sdd/12-dashboard-visao-geral.md) |
| US-47-03 | Salvar rascunho e resolver conflito | 3 | [SPEC-47](../sdd/47-formulario-validado-anexos.md) |
| US-14-01 | Buscar e filtrar produtos | 3 | [SPEC-14](../sdd/14-produtos-dossie.md) |
| US-14-02 | Exibir ficha e identificadores | 5 | [SPEC-14](../sdd/14-produtos-dossie.md) |
| US-22-02 | Gerenciar usuários e escopos | 3 | [SPEC-22](../sdd/22-configuracoes-integracoes.md) |
| US-48-03 | Solicitar transição e reatribuição | 5 | [SPEC-48](../sdd/48-quadro-tarefas-dependencias.md) |

**Carga:** 10 stories / 38 pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.

**Saída e demonstração:** Incremento parcial; aceitar stories sem antecipar o gate da etapa. Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado.

### S13 — Central de comando / Aceite do MVP

**Objetivo:** Entregar páginas de operação, aprovações e controle da equipe. Fechar caso completo, relatórios básicos e notificações internas.

**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.

| Story | Entrega | Pontos | Fonte |
|---|---|---|---|
| US-13-01 | Abrir e localizar casos | 3 | [SPEC-13](../sdd/13-diagnosticos-caso.md) |
| US-13-02 | Relacionar hipóteses e evidências | 5 | [SPEC-13](../sdd/13-diagnosticos-caso.md) |
| US-19-01 | Mostrar papéis e trabalho atual | 3 | [SPEC-19](../sdd/19-equipe-tarefas.md) |
| US-19-02 | Gerir fila e dependências | 5 | [SPEC-19](../sdd/19-equipe-tarefas.md) |
| US-23-03 | Responder perguntas com fontes | 5 | [SPEC-23](../sdd/23-conversa-contextual.md) |
| US-43-03 | Solicitar decisão versionada | 5 | [SPEC-43](../sdd/43-comparador-versoes-decisao.md) |
| US-43-04 | Recuperar incerteza e validar teclado | 3 | [SPEC-43](../sdd/43-comparador-versoes-decisao.md) |
| US-22-03 | Configurar autonomia e limites | 5 | [SPEC-22](../sdd/22-configuracoes-integracoes.md) |
| US-44-03 | Abrir correlação e referências autorizadas | 3 | [SPEC-44](../sdd/44-linha-tempo-auditoria.md) |
| US-44-04 | Atualizar mantendo foco e leitura | 2 | [SPEC-44](../sdd/44-linha-tempo-auditoria.md) |

**Carga:** 10 stories / 39 pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.

**Saída e demonstração:** Demonstração integrada com permissão e contexto. Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado.

### S14 — Aceite do MVP

**Objetivo:** Fechar caso completo, relatórios básicos e notificações internas.

**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.

| Story | Entrega | Pontos | Fonte |
|---|---|---|---|
| US-12-03 | Acompanhar trabalho e resultados | 3 | [SPEC-12](../sdd/12-dashboard-visao-geral.md) |
| US-12-04 | Tratar atraso e falha parcial | 3 | [SPEC-12](../sdd/12-dashboard-visao-geral.md) |
| US-14-03 | Validar fatos com comprovações | 5 | [SPEC-14](../sdd/14-produtos-dossie.md) |
| US-14-04 | Conectar plano, histórico e módulos | 3 | [SPEC-14](../sdd/14-produtos-dossie.md) |
| US-20-03 | Registrar decisão versionada | 5 | [SPEC-20](../sdd/20-central-aprovacoes.md) |
| US-20-04 | Acompanhar decisão e revogação | 3 | [SPEC-20](../sdd/20-central-aprovacoes.md) |
| US-21-01 | Consultar histórico de trabalho | 3 | [SPEC-21](../sdd/21-relatorios-historico.md) |
| US-21-02 | Emitir relatório operacional do MVP | 3 | [SPEC-21](../sdd/21-relatorios-historico.md) |
| US-24-01 | Receber avisos internos relevantes | 3 | [SPEC-24](../sdd/24-notificacoes.md) |
| US-24-02 | Agrupar e reconhecer notificações | 3 | [SPEC-24](../sdd/24-notificacoes.md) |
| US-48-04 | Qualificar teclado e atualização concorrente | 3 | [SPEC-48](../sdd/48-quadro-tarefas-dependencias.md) |
| US-13-03 | Acompanhar plano e bloqueios | 3 | [SPEC-13](../sdd/13-diagnosticos-caso.md) |

**Carga:** 12 stories / 40 pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.

**Saída e demonstração:** Incremento parcial; aceitar stories sem antecipar o gate da etapa. Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado.

### S15 — Aceite do MVP / Preparação comercial

**Objetivo:** Fechar caso completo, relatórios básicos e notificações internas. Entregar Mercado, Logística, Finanças e visão operacional/econômica.

**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.

| Story | Entrega | Pontos | Fonte |
|---|---|---|---|
| US-13-04 | Encerrar e reabrir com evidência | 3 | [SPEC-13](../sdd/13-diagnosticos-caso.md) |
| US-19-03 | Consultar permissões e consumo | 3 | [SPEC-19](../sdd/19-equipe-tarefas.md) |
| US-19-04 | Pausar sem perder ações em andamento | 5 | [SPEC-19](../sdd/19-equipe-tarefas.md) |
| US-23-04 | Acompanhar trabalho e ações autorizadas | 3 | [SPEC-23](../sdd/23-conversa-contextual.md) |
| US-29-01 | Construir mapa de intenções | 5 | [SPEC-29](../sdd/29-mercado-descoberta.md) |
| US-29-02 | Comparar alternativas de mercado | 5 | [SPEC-29](../sdd/29-mercado-descoberta.md) |
| US-29-03 | Priorizar oportunidades | 3 | [SPEC-29](../sdd/29-mercado-descoberta.md) |
| US-29-04 | Entregar briefing e avaliar uso | 3 | [SPEC-29](../sdd/29-mercado-descoberta.md) |
| US-32-01 | Diagnosticar compra e entrega | 5 | [SPEC-32](../sdd/32-oferta-estoque-logistica.md) |
| US-32-02 | Mapear estoque e capacidade | 5 | [SPEC-32](../sdd/32-oferta-estoque-logistica.md) |

**Carga:** 10 stories / 40 pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.

**Saída e demonstração:** G2: correção ponta a ponta e baseline de isolamento, auditoria e restauração antes de dados reais. Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado.

### S16 — Preparação comercial

**Objetivo:** Entregar Mercado, Logística, Finanças e visão operacional/econômica.

**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.

| Story | Entrega | Pontos | Fonte |
|---|---|---|---|
| US-32-03 | Comparar alternativas logísticas | 5 | [SPEC-32](../sdd/32-oferta-estoque-logistica.md) |
| US-32-04 | Emitir limites e verificar melhorias | 3 | [SPEC-32](../sdd/32-oferta-estoque-logistica.md) |
| US-33-01 | Montar ficha econômica versionada | 5 | [SPEC-33](../sdd/33-financas-precificacao.md) |
| US-33-02 | Calcular contribuição e indicadores | 5 | [SPEC-33](../sdd/33-financas-precificacao.md) |
| US-33-03 | Simular preço, desconto e aquisição | 5 | [SPEC-33](../sdd/33-financas-precificacao.md) |
| US-33-04 | Propor e revisar limites comerciais | 5 | [SPEC-33](../sdd/33-financas-precificacao.md) |
| US-46-03 | Consumir limites econômicos validados | 3 | [SPEC-46](../sdd/46-medidor-orcamento-exposicao.md) |
| US-18-01 | Consultar oferta e capacidade | 5 | [SPEC-18](../sdd/18-oferta-logistica-financas.md) |

**Carga:** 8 stories / 36 pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.

**Saída e demonstração:** Incremento parcial; aceitar stories sem antecipar o gate da etapa. Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado.

### S17 — Preparação comercial / Conteúdo e preparação

**Objetivo:** Entregar Mercado, Logística, Finanças e visão operacional/econômica. Entregar agente de Conteúdo e studio inicial de listing.

**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.

| Story | Entrega | Pontos | Fonte |
|---|---|---|---|
| US-18-02 | Compor modelo de custos | 5 | [SPEC-18](../sdd/18-oferta-logistica-financas.md) |
| US-30-01 | Conferir ficha e alegações | 5 | [SPEC-30](../sdd/30-conteudo-conversao.md) |
| US-30-02 | Compor conteúdo por marketplace | 5 | [SPEC-30](../sdd/30-conteudo-conversao.md) |
| US-30-03 | Preparar materiais visuais e de marca | 3 | [SPEC-30](../sdd/30-conteudo-conversao.md) |
| US-30-04 | Versionar e entregar pacote revisável | 5 | [SPEC-30](../sdd/30-conteudo-conversao.md) |
| US-47-04 | Aplicar esquema contextual de listing | 3 | [SPEC-47](../sdd/47-formulario-validado-anexos.md) |
| US-15-01 | Editar conteúdo com origem factual | 5 | [SPEC-15](../sdd/15-studio-listings.md) |
| US-15-02 | Preparar ativos e variações | 5 | [SPEC-15](../sdd/15-studio-listings.md) |

**Carga:** 8 stories / 36 pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.

**Saída e demonstração:** Custos, capacidade e posicionamento validados. Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado.

### S18 — Conteúdo e preparação / Publicação e listing / Personalização e programas

**Objetivo:** Entregar agente de Conteúdo e studio inicial de listing. Concluir studio, validação e publicação/reconciliação de conteúdo. Entregar Custom, avaliações de programas e suporte autorizado.

**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.

| Story | Entrega | Pontos | Fonte |
|---|---|---|---|
| US-18-03 | Comparar preço e logística | 5 | [SPEC-18](../sdd/18-oferta-logistica-financas.md) |
| US-18-04 | Preparar mudança comercial controlada | 3 | [SPEC-18](../sdd/18-oferta-logistica-financas.md) |
| US-15-03 | Comparar e submeter versão | 5 | [SPEC-15](../sdd/15-studio-listings.md) |
| US-15-04 | Acompanhar publicação e confirmação | 5 | [SPEC-15](../sdd/15-studio-listings.md) |
| US-31-01 | Avaliar necessidade e elegibilidade | 5 | [SPEC-31](../sdd/31-personalizacao-custom.md) |
| US-31-02 | Desenhar opções e restrições | 5 | [SPEC-31](../sdd/31-personalizacao-custom.md) |
| US-31-03 | Validar economia e atendimento | 5 | [SPEC-31](../sdd/31-personalizacao-custom.md) |
| US-31-04 | Testar fluxo do comprador à produção | 5 | [SPEC-31](../sdd/31-personalizacao-custom.md) |

**Carga:** 8 stories / 38 pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.

**Saída e demonstração:** Ficha, lacunas e proposta revisável sem fatos inventados. G3: listing fiel e estado verificado. Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado.

### S19 — Personalização e programas

**Objetivo:** Entregar Custom, avaliações de programas e suporte autorizado.

**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.

| Story | Entrega | Pontos | Fonte |
|---|---|---|---|
| US-38-01 | Construir matriz contextual de programas | 5 | [SPEC-38](../sdd/38-programas-servicos-suporte.md) |
| US-38-02 | Preparar parecer econômico e operacional | 5 | [SPEC-38](../sdd/38-programas-servicos-suporte.md) |
| US-38-03 | Preparar e autorizar suporte | 5 | [SPEC-38](../sdd/38-programas-servicos-suporte.md) |
| US-38-04 | Acompanhar implantação e respostas | 5 | [SPEC-38](../sdd/38-programas-servicos-suporte.md) |
| US-17-01 | Avaliar necessidade e condições locais | 3 | [SPEC-17](../sdd/17-personalizacao-programas.md) |
| US-17-02 | Configurar modelo de personalização | 5 | [SPEC-17](../sdd/17-personalizacao-programas.md) |
| US-17-03 | Validar operação e economia | 5 | [SPEC-17](../sdd/17-personalizacao-programas.md) |
| US-17-04 | Testar e verificar implantação | 5 | [SPEC-17](../sdd/17-personalizacao-programas.md) |

**Carga:** 8 stories / 38 pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.

**Saída e demonstração:** Elegibilidade e fluxo local demonstrados no escopo. Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado.

### S20 — Aquisição controlada

**Objetivo:** Entregar Ads e campanhas dentro de limites econômicos.

**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.

| Story | Entrega | Pontos | Fonte |
|---|---|---|---|
| US-34-01 | Avaliar prontidão para aquisição | 5 | [SPEC-34](../sdd/34-ads-aquisicao.md) |
| US-34-02 | Preparar campanha revisável | 5 | [SPEC-34](../sdd/34-ads-aquisicao.md) |
| US-34-03 | Executar ajustes dentro de limites | 8 | [SPEC-34](../sdd/34-ads-aquisicao.md) |
| US-34-04 | Avaliar entrega e resultado | 5 | [SPEC-34](../sdd/34-ads-aquisicao.md) |
| US-46-04 | Acompanhar exposição contínua de Ads | 5 | [SPEC-46](../sdd/46-medidor-orcamento-exposicao.md) |
| US-16-01 | Consultar campanhas e qualidade | 5 | [SPEC-16](../sdd/16-crescimento-campanhas.md) |
| US-16-02 | Preparar teste limitado | 5 | [SPEC-16](../sdd/16-crescimento-campanhas.md) |

**Carga:** 7 stories / 38 pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.

**Saída e demonstração:** Incremento parcial; aceitar stories sem antecipar o gate da etapa. Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado.

### S21 — Aquisição controlada / Experimentação / Aprendizado e comunicação

**Objetivo:** Entregar Ads e campanhas dentro de limites econômicos. Entregar desenho, acompanhamento e decisão de experimentos. Ampliar relatórios e notificações sem ruído ou vazamento.

**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.

| Story | Entrega | Pontos | Fonte |
|---|---|---|---|
| US-16-03 | Acompanhar gasto e ajustes | 5 | [SPEC-16](../sdd/16-crescimento-campanhas.md) |
| US-36-01 | Preparar desenho de experimento | 5 | [SPEC-36](../sdd/36-experimentos-crescimento.md) |
| US-36-02 | Vincular autorização e intervenção | 5 | [SPEC-36](../sdd/36-experimentos-crescimento.md) |
| US-36-03 | Monitorar proteções e desvios | 5 | [SPEC-36](../sdd/36-experimentos-crescimento.md) |
| US-36-04 | Avaliar e registrar decisão | 5 | [SPEC-36](../sdd/36-experimentos-crescimento.md) |
| US-16-04 | Relacionar experimento e decisão | 5 | [SPEC-16](../sdd/16-crescimento-campanhas.md) |
| US-21-03 | Comparar resultados e limitações | 5 | [SPEC-21](../sdd/21-relatorios-historico.md) |
| US-21-04 | Exportar escopo autorizado | 3 | [SPEC-21](../sdd/21-relatorios-historico.md) |

**Carga:** 8 stories / 38 pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.

**Saída e demonstração:** G4: teste autorizado, entrega e contenção verificáveis. Resultado positivo, negativo ou inconclusivo rastreável. Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado.

### S22 — Aprendizado e comunicação / Expansão de contexto / Qualificação operacional / Piloto e liberação

**Objetivo:** Ampliar relatórios e notificações sem ruído ou vazamento. Qualificar configuração de mais contas e acesso isolado. Conferir segurança, custos, observabilidade e recuperação. Demonstrar restauração, continuidade e critérios do piloto.

**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.

| Story | Entrega | Pontos | Fonte |
|---|---|---|---|
| US-24-03 | Configurar preferências e canais | 3 | [SPEC-24](../sdd/24-notificacoes.md) |
| US-24-04 | Acompanhar entrega e acesso | 3 | [SPEC-24](../sdd/24-notificacoes.md) |
| US-22-04 | Habilitar expansão entre contextos | 5 | [SPEC-22](../sdd/22-configuracoes-integracoes.md) |
| US-10-03 | Qualificar isolamento e resposta a incidentes | 5 | [SPEC-10](../sdd/10-seguranca-observabilidade-operacao.md) |
| US-10-04 | Ensaiar restauração e liberar piloto | 5 | [SPEC-10](../sdd/10-seguranca-observabilidade-operacao.md) |

**Carga:** 5 stories / 21 pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.

**Saída e demonstração:** Decisão e resultado acessíveis ao gestor. Nenhuma mistura de dados, moedas ou permissões. Testes negativos e falhas de plataforma exercitados. G5: decisão humana de liberação com evidências. Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado.

## 5. Gestão de capacidade e mudanças

Na primeira reunião de planejamento, validar ou substituir a hipótese de 40 pontos pela capacidade da equipe. A distribuição atual não excede essa hipótese, mas isso não comprova que a equipe a executará. Mover uma story exige mover consumidores dependentes quando necessário. Preservar IDs e atualizar specs, backlog e schedule.json. Não converter pontos em horas nem a quantidade de sprints em prazo comercial antes desse refinamento.

Itens distantes exigem novo refinamento. Mudanças em integração, budget, prioridade de Custom ou quantidade de contas devem ser registradas no log de decisões.

## 6. Definições de Ready/Done

Aplicam-se as definições do PRD e de cada spec. O aceite de software exige evidência de implementação; este plano é exclusivamente documental.
