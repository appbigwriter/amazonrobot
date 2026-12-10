# Team Amazon — Inventário de páginas e elementos

**Status:** PLANEJADO. Elementos possuem spec dona; componentes reutilizáveis críticos têm SPEC-39 a SPEC-48 independentes.

## 1. Páginas e rotas propostas

| Spec | Página | Rotas |
|---|---|---|
| [SPEC-11](../sdd/11-onboarding-entrevista.md) | Onboarding e entrevista | `/onboarding`. |
| [SPEC-12](../sdd/12-dashboard-visao-geral.md) | Dashboard e visão geral | `/visao-geral`. |
| [SPEC-13](../sdd/13-diagnosticos-caso.md) | Diagnósticos e caso | `/diagnosticos; /diagnosticos/:caseId`. |
| [SPEC-14](../sdd/14-produtos-dossie.md) | Produtos e dossiê | `/produtos; /produtos/:productId`. |
| [SPEC-15](../sdd/15-studio-listings.md) | Studio de listings | `/produtos/:productId/listing`. |
| [SPEC-16](../sdd/16-crescimento-campanhas.md) | Crescimento e campanhas | `/crescimento; /crescimento/campanhas/:campaignId`. |
| [SPEC-17](../sdd/17-personalizacao-programas.md) | Personalização e programas | `/programas; /produtos/:productId/personalizacao`. |
| [SPEC-18](../sdd/18-oferta-logistica-financas.md) | Oferta, logística e finanças | `/produtos/:productId/operacao`. |
| [SPEC-19](../sdd/19-equipe-tarefas.md) | Equipe e tarefas | `/equipe; /equipe/:agentId; /tarefas/:taskId`. |
| [SPEC-20](../sdd/20-central-aprovacoes.md) | Central de aprovações | `/aprovacoes; /aprovacoes/:proposalId`. |
| [SPEC-21](../sdd/21-relatorios-historico.md) | Relatórios e histórico | `/relatorios; /historico`. |
| [SPEC-22](../sdd/22-configuracoes-integracoes.md) | Configurações e integrações | `/configuracoes; /configuracoes/integracoes`. |
| [SPEC-23](../sdd/23-conversa-contextual.md) | Conversa contextual | `/conversa; painel persistente em páginas autorizadas`. |
| [SPEC-24](../sdd/24-notificacoes.md) | Notificações | `/notificacoes; /configuracoes/notificacoes`. |

## 2. Componentes reutilizáveis com documento próprio

| Spec | Elemento | Sprints |
|---|---|---|
| [SPEC-39](../sdd/39-seletor-contexto.md) | Elemento — seletor de contexto | S02, S03 |
| [SPEC-40](../sdd/40-indicador-metrica.md) | Elemento — indicador de métrica | S03, S11 |
| [SPEC-41](../sdd/41-tabela-filtros-paginacao.md) | Elemento — tabela, filtros e paginação | S03, S04, S11 |
| [SPEC-42](../sdd/42-visualizador-evidencias.md) | Elemento — visualizador de evidências | S05, S06, S11 |
| [SPEC-43](../sdd/43-comparador-versoes-decisao.md) | Elemento — comparador de versões e decisão | S07, S11, S13 |
| [SPEC-44](../sdd/44-linha-tempo-auditoria.md) | Elemento — linha do tempo de auditoria | S07, S13 |
| [SPEC-45](../sdd/45-controle-pausa-retomada.md) | Elemento — controle de pausa e retomada | S10, S12 |
| [SPEC-46](../sdd/46-medidor-orcamento-exposicao.md) | Elemento — medidor de orçamento e exposição | S08, S16, S20 |
| [SPEC-47](../sdd/47-formulario-validado-anexos.md) | Elemento — formulário validado e anexos | S04, S12, S17 |
| [SPEC-48](../sdd/48-quadro-tarefas-dependencias.md) | Elemento — quadro de tarefas e dependências | S06, S12, S14 |

## 3. Todos os elementos identificados

| ID | Descrição e regra na spec | Spec dona |
|---|---|---|
| E-01-01 | E-01-01 — Seletor de contexto — Seleciona operação, conta e marketplace permitidos; mostra moeda e fuso; informa rascunhos não salvos. | [SPEC-01](../sdd/01-identidade-contexto.md) |
| E-01-02 | E-01-02 — Matriz de acesso — Ler, preparar, aprovar, executar e administrar são competências distintas; papéis não concedem acesso a contas não vinculadas. | [SPEC-01](../sdd/01-identidade-contexto.md) |
| E-01-03 | E-01-03 — Sessão e revogação — Sessão possui identidade e versão de acesso; revogação invalida próximas chamadas e tarefas ainda não despachadas. | [SPEC-01](../sdd/01-identidade-contexto.md) |
| E-02-01 | E-02-01 — Identidade comercial — Product guarda ficha validada; CatalogItem guarda ASIN por marketplace; Offer guarda SKU e condições por conta/marketplace. | [SPEC-02](../sdd/02-modelo-dados.md) |
| E-02-02 | E-02-02 — Trabalho e decisão — Case, Task, Hypothesis, Proposal, Approval, Execution e Verification possuem relações e autores próprios. | [SPEC-02](../sdd/02-modelo-dados.md) |
| E-02-03 | E-02-03 — Snapshots de estado — ObservedSnapshot, DesiredRevision, SubmittedPayload e ConfirmedSnapshot preservam versões, fontes e datas. | [SPEC-02](../sdd/02-modelo-dados.md) |
| E-03-01 | E-03-01 — Registro de capacidades — Por objeto e marketplace: leitura, escrita, verificação, autorização, granularidade, frequência, limites e alternativa assistida. | [SPEC-03](../sdd/03-integracoes-importacao.md) |
| E-03-02 | E-03-02 — Importador com prévia — Detecta formato conhecido; permite mapear campos e confirmar conta, período e moeda antes de incorporar. | [SPEC-03](../sdd/03-integracoes-importacao.md) |
| E-03-03 | E-03-03 — Sincronizador — Mantém cursor, tentativas e atualização; distingue falha, cobertura ausente, dados parciais e ausência real de registros. | [SPEC-03](../sdd/03-integracoes-importacao.md) |
| E-04-01 | E-04-01 — Registro de evidência — Fonte, autor, período, contexto, datas, arquivo/trecho e classificação de confiabilidade. | [SPEC-04](../sdd/04-evidencias-arquivos-memoria.md) |
| E-04-02 | E-04-02 — Dossiê factual — Atributo possui valor, origem, vigência, validação e contradições; ficha técnica exige confirmação por atributo. | [SPEC-04](../sdd/04-evidencias-arquivos-memoria.md) |
| E-04-03 | E-04-03 — Biblioteca de ativos — Tipo, tamanho, checksum, acesso e vínculos; revisão e descarte respeitam retenção e referências. | [SPEC-04](../sdd/04-evidencias-arquivos-memoria.md) |
| E-05-01 | E-05-01 — Dicionário de métricas — Nome, fórmula, unidade, fonte, dimensões, denominadores, janela de atribuição e vigência. | [SPEC-05](../sdd/05-metricas-qualidade.md) |
| E-05-02 | E-05-02 — Observações e séries — Valores por contexto, produto, período, moeda e fonte com situação de qualidade e datas de coleta/observação. | [SPEC-05](../sdd/05-metricas-qualidade.md) |
| E-05-03 | E-05-03 — Consulta analítica — Filtros e comparabilidade explícitos; indicadores derivados carregam referências das entradas e fórmula. | [SPEC-05](../sdd/05-metricas-qualidade.md) |
| E-06-01 | E-06-01 — Caso e hipóteses — Problema, contexto, objetos, evidências, explicações alternativas e critério de resolução. | [SPEC-06](../sdd/06-casos-tarefas-workflow.md) |
| E-06-02 | E-06-02 — Fila e dependências — Tarefa com responsável, prioridade, resultado esperado e bloqueios com próxima ação. | [SPEC-06](../sdd/06-casos-tarefas-workflow.md) |
| E-06-03 | E-06-03 — Máquina de estados — Detectado, investigação, ação preparada, aprovação quando necessária, execução, verificação e conclusão; também espera, bloqueio, falha e cancelamento. | [SPEC-06](../sdd/06-casos-tarefas-workflow.md) |
| E-07-01 | E-07-01 — Política persistente — Ator, ação, objetos, contexto, campos, faixas, validade e pré-condições delimitam autorização. | [SPEC-07](../sdd/07-autorizacao-orcamentos.md) |
| E-07-02 | E-07-02 — Aprovação versionada — Decisão com autor competente, revisão, condições e validade; mudança material exige avaliação. | [SPEC-07](../sdd/07-autorizacao-orcamentos.md) |
| E-07-03 | E-07-03 — Reserva de orçamento — Reserva atômica antes do despacho; confirmação e reconciliação controlam gasto conhecido e exposição pendente. | [SPEC-07](../sdd/07-autorizacao-orcamentos.md) |
| E-08-01 | E-08-01 — Despachante — Valida contexto, revisão, política, orçamento, atualidade e exclusividade antes da chamada externa. | [SPEC-08](../sdd/08-execucao-reconciliacao-pausa.md) |
| E-08-02 | E-08-02 — Reconciliador — Consulta estado efetivo e identifica aplicação total, parcial, rejeição ou divergência. | [SPEC-08](../sdd/08-execucao-reconciliacao-pausa.md) |
| E-08-03 | E-08-03 — Pausa e compensação — Pausa novos envios; mantém reconciliação; compensação é nova proposta autorizada com limitações explícitas. | [SPEC-08](../sdd/08-execucao-reconciliacao-pausa.md) |
| E-09-01 | E-09-01 — Estrutura e navegação — Menu de oito áreas, seletor global de conta/marketplace, período explícito e acesso contextual ao Orquestrador. | [SPEC-09](../sdd/09-interface-elementos-navegacao.md) |
| E-09-02 | E-09-02 — Elementos informativos — Cartão de indicador, marcador de fonte/atualização, tabela, filtros, badges e painel de evidência com detalhamento. | [SPEC-09](../sdd/09-interface-elementos-navegacao.md) |
| E-09-03 | E-09-03 — Elementos de decisão — Comparador antes/depois, formulário validado, confirmação, ações por permissão, linha do tempo e controle de pausa. | [SPEC-09](../sdd/09-interface-elementos-navegacao.md) |
| E-10-01 | E-10-01 — Proteção e configuração — Referências de segredo, ambientes separados, logs saneados e acesso mínimo a arquivos e serviços. | [SPEC-10](../sdd/10-seguranca-observabilidade-operacao.md) |
| E-10-02 | E-10-02 — Telemetria e consumo — Correlação por caso/tarefa/execução, falhas, latência, tentativas e consumo; limites de IA independentes de Ads. | [SPEC-10](../sdd/10-seguranca-observabilidade-operacao.md) |
| E-10-03 | E-10-03 — Recuperação e release — Backup/restauração, retenção, resposta a incidentes, homologação e retorno sem reenviar ações externas. | [SPEC-10](../sdd/10-seguranca-observabilidade-operacao.md) |
| E-11-01 | E-11-01 — Identidade — Conta, marketplace, marca, responsável e objetivos com origem e data. | [SPEC-11](../sdd/11-onboarding-entrevista.md) |
| E-11-02 | E-11-02 — Fontes — Modo conectado, leitura, importação ou assistido, com capacidade efetivamente validada. | [SPEC-11](../sdd/11-onboarding-entrevista.md) |
| E-11-03 | E-11-03 — Produtos — Seleção paginada por produto/ASIN/SKU e motivo de prioridade. | [SPEC-11](../sdd/11-onboarding-entrevista.md) |
| E-11-04 | E-11-04 — Entrevista — Pergunta, finalidade, resposta, documento e opção ainda não sei. | [SPEC-11](../sdd/11-onboarding-entrevista.md) |
| E-11-05 | E-11-05 — Revisão — Dossiê, pendências, premissas e plano inicial. | [SPEC-11](../sdd/11-onboarding-entrevista.md) |
| E-12-01 | E-12-01 — Contexto — Conta, marketplace, moeda, fuso e período. | [SPEC-12](../sdd/12-dashboard-visao-geral.md) |
| E-12-02 | E-12-02 — Indicadores — Receita, pedidos, visitas, conversão, margem e Ads conforme cobertura; fonte e definição acessíveis. | [SPEC-12](../sdd/12-dashboard-visao-geral.md) |
| E-12-03 | E-12-03 — Problemas — Prioridade, alcance e link ao caso. | [SPEC-12](../sdd/12-dashboard-visao-geral.md) |
| E-12-04 | E-12-04 — Decisões e trabalho — Filas distintas, com responsável e próxima ação. | [SPEC-12](../sdd/12-dashboard-visao-geral.md) |
| E-12-05 | E-12-05 — Resultados e dados — Efeito observado e limitações; falha técnica separada de problema comercial. | [SPEC-12](../sdd/12-dashboard-visao-geral.md) |
| E-13-01 | E-13-01 — Fila — Estado, prioridade, produto, responsável, idade e próxima ação; filtros e cursor. | [SPEC-13](../sdd/13-diagnosticos-caso.md) |
| E-13-02 | E-13-02 — Abertura — Descrição, origem, período, produtos e evidência inicial. | [SPEC-13](../sdd/13-diagnosticos-caso.md) |
| E-13-03 | E-13-03 — Investigação — Hipóteses classificadas e verificações relacionadas. | [SPEC-13](../sdd/13-diagnosticos-caso.md) |
| E-13-04 | E-13-04 — Plano — Tarefas, bloqueios e links para propostas e execuções. | [SPEC-13](../sdd/13-diagnosticos-caso.md) |
| E-13-05 | E-13-05 — Resolução — Critério, evidência final, conclusão, limitações e reabertura. | [SPEC-13](../sdd/13-diagnosticos-caso.md) |
| E-14-01 | E-14-01 — Lista — Busca por nome, marca, ASIN e SKU; filtros de oferta, pendência e responsável. | [SPEC-14](../sdd/14-produtos-dossie.md) |
| E-14-02 | E-14-02 — Cabeçalho — Produto, contexto, estado conhecido de cadastro e disponibilidade com fonte. | [SPEC-14](../sdd/14-produtos-dossie.md) |
| E-14-03 | E-14-03 — Ficha — Atributo, unidade, valor, origem e validação; separar fato e sugestão. | [SPEC-14](../sdd/14-produtos-dossie.md) |
| E-14-04 | E-14-04 — Identificadores — Relações produto/ASIN/SKU e ofertas por conta/marketplace. | [SPEC-14](../sdd/14-produtos-dossie.md) |
| E-14-05 | E-14-05 — Abas e plano — Listing, descoberta, Custom, logística, economia, Ads, casos e histórico; explicar módulos indisponíveis. | [SPEC-14](../sdd/14-produtos-dossie.md) |
| E-15-01 | E-15-01 — Estrutura — Categoria, tipo, campos necessários e caminho novo produto/oferta existente. | [SPEC-15](../sdd/15-studio-listings.md) |
| E-15-02 | E-15-02 — Editor — Atual, proposto, fato de origem, limite aplicável e validação por campo. | [SPEC-15](../sdd/15-studio-listings.md) |
| E-15-03 | E-15-03 — Ativos e variações — Fotos, sequência, briefings, vídeo e estrutura proposta de variações. | [SPEC-15](../sdd/15-studio-listings.md) |
| E-15-04 | E-15-04 — Revisão — Diferenças, alegações, campos sem controle do vendedor e pendências bloqueantes. | [SPEC-15](../sdd/15-studio-listings.md) |
| E-15-05 | E-15-05 — Publicação — Versão, autorização, modo conectado/assistido e confirmação externa. | [SPEC-15](../sdd/15-studio-listings.md) |
| E-16-01 | E-16-01 — Oportunidades — Evidência, benefício esperado, esforço, custo, dependência e próxima ação. | [SPEC-16](../sdd/16-crescimento-campanhas.md) |
| E-16-02 | E-16-02 — Campanhas — Produto, objetivo, estado observado, gasto e maturidade; filtros e paginação. | [SPEC-16](../sdd/16-crescimento-campanhas.md) |
| E-16-03 | E-16-03 — Proposta — Produtos, segmentação, lances, orçamento, duração e critérios de parada. | [SPEC-16](../sdd/16-crescimento-campanhas.md) |
| E-16-04 | E-16-04 — Economia — Realizado, reservado, limite e saldo; margem e custos faltantes. | [SPEC-16](../sdd/16-crescimento-campanhas.md) |
| E-16-05 | E-16-05 — Resultados — Métricas atribuídas, janela de atribuição, experimento e limitações. | [SPEC-16](../sdd/16-crescimento-campanhas.md) |
| E-17-01 | E-17-01 — Programas — Necessidade, disponibilidade observada, elegibilidade, custo e próxima verificação. | [SPEC-17](../sdd/17-personalizacao-programas.md) |
| E-17-02 | E-17-02 — Parecer — Benefícios esperados, restrições, fonte local e alternativas. | [SPEC-17](../sdd/17-personalizacao-programas.md) |
| E-17-03 | E-17-03 — Modelo — Opções conforme capacidade validada, texto, arquivo, limites e instruções. | [SPEC-17](../sdd/17-personalizacao-programas.md) |
| E-17-04 | E-17-04 — Produção — Prazo, custo adicional, capacidade e transmissão de especificações. | [SPEC-17](../sdd/17-personalizacao-programas.md) |
| E-17-05 | E-17-05 — Teste — Entradas, resultado esperado, evidência e estado da implantação. | [SPEC-17](../sdd/17-personalizacao-programas.md) |
| E-18-01 | E-18-01 — Oferta — SKU, preço, estoque, frete, prazo e estado observado por região consultada. | [SPEC-18](../sdd/18-oferta-logistica-financas.md) |
| E-18-02 | E-18-02 — Capacidade — Produção, expedição, ocupação e restrições por período. | [SPEC-18](../sdd/18-oferta-logistica-financas.md) |
| E-18-03 | E-18-03 — Custos — Componentes, unidade, moeda, vigência, origem e custos ausentes. | [SPEC-18](../sdd/18-oferta-logistica-financas.md) |
| E-18-04 | E-18-04 — Cenários — Alternativas de preço e atendimento com contribuição estimada. | [SPEC-18](../sdd/18-oferta-logistica-financas.md) |
| E-18-05 | E-18-05 — Proposta — Antes/depois, produtos, período, limites e verificação. | [SPEC-18](../sdd/18-oferta-logistica-financas.md) |
| E-19-01 | E-19-01 — Diretório — Orquestrador e nove especialistas com papel, disponibilidade e módulo habilitado. | [SPEC-19](../sdd/19-equipe-tarefas.md) |
| E-19-02 | E-19-02 — Fila — Tarefa, objetivo, produto, estado, prioridade, responsável e dependência. | [SPEC-19](../sdd/19-equipe-tarefas.md) |
| E-19-03 | E-19-03 — Permissões — Acesso efetivo, limites, validade e referência à regra. | [SPEC-19](../sdd/19-equipe-tarefas.md) |
| E-19-04 | E-19-04 — Consumo — Uso de IA por tarefa quando mensurável e orçamento separado de Ads. | [SPEC-19](../sdd/19-equipe-tarefas.md) |
| E-19-05 | E-19-05 — Controles — Pausar futuras execuções, cancelar pendentes, repriorizar e solicitar revisão. | [SPEC-19](../sdd/19-equipe-tarefas.md) |
| E-20-01 | E-20-01 — Fila — Tipo, produto/campanha, prioridade, solicitante, custo, validade e estado. | [SPEC-20](../sdd/20-central-aprovacoes.md) |
| E-20-02 | E-20-02 — Comparador — Campos atuais e propostos, alcance e versão do estado usado. | [SPEC-20](../sdd/20-central-aprovacoes.md) |
| E-20-03 | E-20-03 — Fundamentos — Evidências, justificativa, faltantes, riscos concretos e dependências. | [SPEC-20](../sdd/20-central-aprovacoes.md) |
| E-20-04 | E-20-04 — Decisão — Aprovar, solicitar ajustes e rejeitar com motivo; mostrar competência do aprovador. | [SPEC-20](../sdd/20-central-aprovacoes.md) |
| E-20-05 | E-20-05 — Pós-decisão — Autorização aplicada, execução, verificação e limites de reversão. | [SPEC-20](../sdd/20-central-aprovacoes.md) |
| E-21-01 | E-21-01 — Seleção do relatório — Tipo, contexto, período, moeda, definições e cobertura. | [SPEC-21](../sdd/21-relatorios-historico.md) |
| E-21-02 | E-21-02 — Resumo de resultado — Saúde, tráfego, conversão, Ads e margem conforme módulos e fontes. | [SPEC-21](../sdd/21-relatorios-historico.md) |
| E-21-03 | E-21-03 — Trabalho — Casos, pendências, tempo em etapa, dependências e falhas. | [SPEC-21](../sdd/21-relatorios-historico.md) |
| E-21-04 | E-21-04 — Timeline — Ator, objeto, versão, motivo, autorização, execução e verificação. | [SPEC-21](../sdd/21-relatorios-historico.md) |
| E-21-05 | E-21-05 — Exportação — Escopo, formato, geração, acesso temporário e proteção de conteúdo. | [SPEC-21](../sdd/21-relatorios-historico.md) |
| E-22-01 | E-22-01 — Usuários — Convite, papel, escopo, situação e revogação conforme política. | [SPEC-22](../sdd/22-configuracoes-integracoes.md) |
| E-22-02 | E-22-02 — Conexões — Fonte, conta, permissões, modo, última sincronização e capacidades. | [SPEC-22](../sdd/22-configuracoes-integracoes.md) |
| E-22-03 | E-22-03 — Importações — Arquivo, mapeamento, prévia, erros por linha e histórico de processamento. | [SPEC-22](../sdd/22-configuracoes-integracoes.md) |
| E-22-04 | E-22-04 — Políticas — Regras por agente/ação, teto, validade, moeda e orçamento de IA separado. | [SPEC-22](../sdd/22-configuracoes-integracoes.md) |
| E-22-05 | E-22-05 — Contextos — Contas/marketplaces habilitados, moeda, fuso e isolamento. | [SPEC-22](../sdd/22-configuracoes-integracoes.md) |
| E-23-01 | E-23-01 — Contexto visível — Conta, marketplace e objeto em foco, com opção de remover ou trocar antes do envio. | [SPEC-23](../sdd/23-conversa-contextual.md) |
| E-23-02 | E-23-02 — Mensagens — Texto, autor, data, fontes e identificação de hipótese ou dado ausente. | [SPEC-23](../sdd/23-conversa-contextual.md) |
| E-23-03 | E-23-03 — Compositor — Pedido, anexos autorizados, estado de envio e prevenção de duplicação. | [SPEC-23](../sdd/23-conversa-contextual.md) |
| E-23-04 | E-23-04 — Trabalho vinculado — Caso/tarefa/proposta, responsável, situação e link para acompanhamento. | [SPEC-23](../sdd/23-conversa-contextual.md) |
| E-23-05 | E-23-05 — Intervenções — Perguntas necessárias, revisão de proposta, pausa e retorno ao contexto original. | [SPEC-23](../sdd/23-conversa-contextual.md) |
| E-24-01 | E-24-01 — Central — Evento, gravidade, objeto, data, estado lido e ação correspondente. | [SPEC-24](../sdd/24-notificacoes.md) |
| E-24-02 | E-24-02 — Agrupamento — Reunir recorrências do mesmo problema sem apagar histórico nem eventos novos relevantes. | [SPEC-24](../sdd/24-notificacoes.md) |
| E-24-03 | E-24-03 — Preferências — Tipo, canal, destinatário, horários e frequência conforme política. | [SPEC-24](../sdd/24-notificacoes.md) |
| E-24-04 | E-24-04 — Entrega — Pendente, entregue, falhou, suprimida ou expirada; distinguir de leitura. | [SPEC-24](../sdd/24-notificacoes.md) |
| E-24-05 | E-24-05 — Origem — Link ao caso, proposta, execução, integração ou resultado que motivou o aviso. | [SPEC-24](../sdd/24-notificacoes.md) |
| E-25-01 | E-25-01 — Triagem — distingue pergunta informativa de pedido executável e detecta repetição. | [SPEC-25](../sdd/25-orquestrador.md) |
| E-25-02 | E-25-02 — Planejador — gera grafo de tarefas e seleciona apenas especialidades necessárias. | [SPEC-25](../sdd/25-orquestrador.md) |
| E-25-03 | E-25-03 — Consolidador — reúne conclusões com evidências e recomenda próximo passo. | [SPEC-25](../sdd/25-orquestrador.md) |
| E-26-01 | E-26-01 — Registro de agentes — resolve versão, especialidade, capacidades e configuração. | [SPEC-26](../sdd/26-runtime-agentes-ferramentas.md) |
| E-26-02 | E-26-02 — Gateway de ferramentas — valida tipo, escopo e autorização determinística. | [SPEC-26](../sdd/26-runtime-agentes-ferramentas.md) |
| E-26-03 | E-26-03 — Executor de sessão — controla tentativas, orçamento, pausa e saída validada. | [SPEC-26](../sdd/26-runtime-agentes-ferramentas.md) |
| E-27-01 | E-27-01 — Triagem de avisos — normaliza ocorrências sem alterar seu significado. | [SPEC-27](../sdd/27-saude-conta-conformidade.md) |
| E-27-02 | E-27-02 — Verificador de aplicabilidade — relaciona regras e contexto regional. | [SPEC-27](../sdd/27-saude-conta-conformidade.md) |
| E-27-03 | E-27-03 — Dossiê de correção — organiza comprovações, proposta e suporte. | [SPEC-27](../sdd/27-saude-conta-conformidade.md) |
| E-28-01 | E-28-01 — Mapa de identidades — relaciona registros e detecta vínculos ambíguos. | [SPEC-28](../sdd/28-catalogo-integridade.md) |
| E-28-02 | E-28-02 — Validador estrutural — confere requisitos e variações. | [SPEC-28](../sdd/28-catalogo-integridade.md) |
| E-28-03 | E-28-03 — Plano por campo — produz diff e destino correto da alteração. | [SPEC-28](../sdd/28-catalogo-integridade.md) |
| E-29-01 | E-29-01 — Mapa de intenções — liga termos a necessidades e atributos reais. | [SPEC-29](../sdd/29-mercado-descoberta.md) |
| E-29-02 | E-29-02 — Quadro competitivo — compara apresentação, preço e oferta no contexto observado. | [SPEC-29](../sdd/29-mercado-descoberta.md) |
| E-29-03 | E-29-03 — Fila de oportunidades — classifica hipótese e próximo teste. | [SPEC-29](../sdd/29-mercado-descoberta.md) |
| E-30-01 | E-30-01 — Compositor por campo — gera conteúdo de acordo com regras e ficha. | [SPEC-30](../sdd/30-conteudo-conversao.md) |
| E-30-02 | E-30-02 — Validador de alegações — rastreia afirmações e pendências. | [SPEC-30](../sdd/30-conteudo-conversao.md) |
| E-30-03 | E-30-03 — Pacote visual e marca — ordena imagens e prepara vídeo/A+ elegíveis. | [SPEC-30](../sdd/30-conteudo-conversao.md) |
| E-31-01 | E-31-01 — Parecer de adequação — separa necessidade, elegibilidade e viabilidade. | [SPEC-31](../sdd/31-personalizacao-custom.md) |
| E-31-02 | E-31-02 — Modelo de personalização — define entradas, opções e restrições. | [SPEC-31](../sdd/31-personalizacao-custom.md) |
| E-31-03 | E-31-03 — Teste operacional — confere captura, produção e prazo. | [SPEC-31](../sdd/31-personalizacao-custom.md) |
| E-32-01 | E-32-01 — Diagnóstico da oferta — mostra disponibilidade e condições observadas. | [SPEC-32](../sdd/32-oferta-estoque-logistica.md) |
| E-32-02 | E-32-02 — Mapa de capacidade — confronta produção, estoque e demanda planejada. | [SPEC-32](../sdd/32-oferta-estoque-logistica.md) |
| E-32-03 | E-32-03 — Comparador logístico — avalia alternativas condicionadas ao produto/programa. | [SPEC-32](../sdd/32-oferta-estoque-logistica.md) |
| E-33-01 | E-33-01 — Ficha econômica — mantém receita, custos e hipóteses por versão. | [SPEC-33](../sdd/33-financas-precificacao.md) |
| E-33-02 | E-33-02 — Simulador — compara preço, promoção, personalização e aquisição. | [SPEC-33](../sdd/33-financas-precificacao.md) |
| E-33-03 | E-33-03 — Limites comerciais — propõe faixas e tetos validados pelo gestor. | [SPEC-33](../sdd/33-financas-precificacao.md) |
| E-34-01 | E-34-01 — Gate de prontidão — confere catálogo, oferta, capacidade e finanças. | [SPEC-34](../sdd/34-ads-aquisicao.md) |
| E-34-02 | E-34-02 — Planejador de campanha — prepara estrutura, hipótese, lances e orçamento. | [SPEC-34](../sdd/34-ads-aquisicao.md) |
| E-34-03 | E-34-03 — Otimizador supervisionado — propõe ajustes e verifica limites antes de executar. | [SPEC-34](../sdd/34-ads-aquisicao.md) |
| E-35-01 | E-35-01 — Verificador analítico — confere compatibilidade e cobertura. | [SPEC-35](../sdd/35-inteligencia-experimentacao-agente.md) |
| E-35-02 | E-35-02 — Construtor de linha de base — fixa situação anterior e variáveis relevantes. | [SPEC-35](../sdd/35-inteligencia-experimentacao-agente.md) |
| E-35-03 | E-35-03 — Avaliador de resultado — compara escopos e documenta incerteza. | [SPEC-35](../sdd/35-inteligencia-experimentacao-agente.md) |
| E-36-01 | E-36-01 — Ficha de experimento — formaliza pergunta e desenho. | [SPEC-36](../sdd/36-experimentos-crescimento.md) |
| E-36-02 | E-36-02 — Monitor de proteções — acompanha limites de custo e operação. | [SPEC-36](../sdd/36-experimentos-crescimento.md) |
| E-36-03 | E-36-03 — Registro de avaliação — preserva resultado, desvios e decisão. | [SPEC-36](../sdd/36-experimentos-crescimento.md) |
| E-37-01 | E-37-01 — Registro de fontes — armazena origem, contexto e acesso. | [SPEC-37](../sdd/37-regras-conhecimento.md) |
| E-37-02 | E-37-02 — Validador de aplicabilidade — avalia região/categoria/validade. | [SPEC-37](../sdd/37-regras-conhecimento.md) |
| E-37-03 | E-37-03 — Índice de dependências — localiza decisões afetadas por atualização. | [SPEC-37](../sdd/37-regras-conhecimento.md) |
| E-38-01 | E-38-01 — Matriz de programas — compara Custom, logística, marca, A+, Store, promoções e análise conforme disponibilidade. | [SPEC-38](../sdd/38-programas-servicos-suporte.md) |
| E-38-02 | E-38-02 — Parecer de adesão — documenta adequação, economia e requisitos. | [SPEC-38](../sdd/38-programas-servicos-suporte.md) |
| E-38-03 | E-38-03 — Dossiê de suporte — separa rascunho, autorização, envio e acompanhamento. | [SPEC-38](../sdd/38-programas-servicos-suporte.md) |
| E-39-01 | E-39-01 — Identidade atual — Conta e marketplace confirmados; moeda e fuso como metadados, sem reinterpretar dados antigos. | [SPEC-39](../sdd/39-seletor-contexto.md) |
| E-39-02 | E-39-02 — Lista autorizada — Opções, pesquisa e indicação de disponibilidade; não exibir contas sem acesso. | [SPEC-39](../sdd/39-seletor-contexto.md) |
| E-39-03 | E-39-03 — Transição — Seleção solicitada, estado pendente, motivo de bloqueio e retorno à seleção anterior. | [SPEC-39](../sdd/39-seletor-contexto.md) |
| E-40-01 | E-40-01 — Valor — Valor opcional, unidade, moeda e precisão de apresentação. | [SPEC-40](../sdd/40-indicador-metrica.md) |
| E-40-02 | E-40-02 — Qualidade — Disponível, parcial, estimado, atrasado, ausente ou não calculável com motivo. | [SPEC-40](../sdd/40-indicador-metrica.md) |
| E-40-03 | E-40-03 — Proveniência — Período, atualização, definição, método e referência à fonte. | [SPEC-40](../sdd/40-indicador-metrica.md) |
| E-41-01 | E-41-01 — Filtro — Campo, tipo, valor, operador permitido e validação acessível. | [SPEC-41](../sdd/41-tabela-filtros-paginacao.md) |
| E-41-02 | E-41-02 — Tabela — Colunas estáveis, linha por ID, status e ações com motivo de indisponibilidade. | [SPEC-41](../sdd/41-tabela-filtros-paginacao.md) |
| E-41-03 | E-41-03 — Pagina e seleção — Cursor, próximas/anteriores, seleção explícita e contagem do alcance. | [SPEC-41](../sdd/41-tabela-filtros-paginacao.md) |
| E-42-01 | E-42-01 — Proveniência — Fonte, autor conhecido, observação, coleta, período, contexto e classificação. | [SPEC-42](../sdd/42-visualizador-evidencias.md) |
| E-42-02 | E-42-02 — Conteúdo — Trecho exato, página/localizador, versão e prévia segura de formato permitido. | [SPEC-42](../sdd/42-visualizador-evidencias.md) |
| E-42-03 | E-42-03 — Vínculos e acesso — Objetos que referenciam a evidência, permissões, retenção e pedido de download. | [SPEC-42](../sdd/42-visualizador-evidencias.md) |
| E-43-01 | E-43-01 — Diff — Campo, antes/depois, tipo da mudança e fonte; omissão, remoção e valor vazio são distintos. | [SPEC-43](../sdd/43-comparador-versoes-decisao.md) |
| E-43-02 | E-43-02 — Contexto da proposta — Objeto, conta, versão, hash, custo, validade e plano de verificação. | [SPEC-43](../sdd/43-comparador-versoes-decisao.md) |
| E-43-03 | E-43-03 — Decisão — Ações permitidas, motivo, pendência e resposta confirmada do servidor. | [SPEC-43](../sdd/43-comparador-versoes-decisao.md) |
| E-44-01 | E-44-01 — Lista temporal — Agrupa eventos por dia com data, ator, ação, resultado e objeto; eventos simultâneos mantêm desempate estável. | [SPEC-44](../sdd/44-linha-tempo-auditoria.md) |
| E-44-02 | E-44-02 — Detalhe de evento — Mostra motivo, correlação, revisão e referências autorizadas, com conteúdo sensível saneado. | [SPEC-44](../sdd/44-linha-tempo-auditoria.md) |
| E-44-03 | E-44-03 — Navegação e atualização — Filtros por tipo/ator/resultado, cursor, link persistente e indicação de novos eventos sem deslocar o foco. | [SPEC-44](../sdd/44-linha-tempo-auditoria.md) |
| E-45-01 | E-45-01 — Indicador de alcance — Mostra global/conta/agente conforme capacidade, estado confirmado, versão, autor e momento. | [SPEC-45](../sdd/45-controle-pausa-retomada.md) |
| E-45-02 | E-45-02 — Confirmação da pausa — Explica retenção de novos envios e continuidade da reconciliação; evita duplo envio. | [SPEC-45](../sdd/45-controle-pausa-retomada.md) |
| E-45-03 | E-45-03 — Retomada supervisionada — Exibe pendências, propostas desatualizadas e revalidação necessária, sem reenviar automaticamente tudo. | [SPEC-45](../sdd/45-controle-pausa-retomada.md) |
| E-46-01 | E-46-01 — Resumo do envelope — Mostra teto operacional, período, moeda, gasto observado, reserva e margem conservadora sem dupla contagem. | [SPEC-46](../sdd/46-medidor-orcamento-exposicao.md) |
| E-46-02 | E-46-02 — Detalhamento de exposição — Separa valores conhecidos/estimados, composição, limites nativos verificados e tolerância operacional. | [SPEC-46](../sdd/46-medidor-orcamento-exposicao.md) |
| E-46-03 | E-46-03 — Alerta e encaminhamento — Informa perda de visibilidade, aumento bloqueado e contenção autorizada; abre proposta, sem executar livremente. | [SPEC-46](../sdd/46-medidor-orcamento-exposicao.md) |
| E-47-01 | E-47-01 — Campo e erro — Rótulo, ajuda, obrigatoriedade, unidade, valor, origem e erro associado; diferença entre ausente e inválido. | [SPEC-47](../sdd/47-formulario-validado-anexos.md) |
| E-47-02 | E-47-02 — Anexo e comprovação — Upload com progresso, tipo/tamanho, status de análise e referência de evidência; não renderizar conteúdo não liberado. | [SPEC-47](../sdd/47-formulario-validado-anexos.md) |
| E-47-03 | E-47-03 — Rascunho e conflito — Guardar revisão; recuperar formulário e comparar versão concorrente sem sobrescrever alteração alheia. | [SPEC-47](../sdd/47-formulario-validado-anexos.md) |
| E-48-01 | E-48-01 — Cartão de tarefa — Identificador, objetivo, responsável, prioridade, estado, próxima ação e motivo de bloqueio com rótulos. | [SPEC-48](../sdd/48-quadro-tarefas-dependencias.md) |
| E-48-02 | E-48-02 — Dependências — Lista de predecessoras e resultados necessários; visualização resumida navegável sem exigir grafo ilimitado. | [SPEC-48](../sdd/48-quadro-tarefas-dependencias.md) |
| E-48-03 | E-48-03 — Ações e ordenação — Solicita transição, atribuição ou prioridade conforme capacidades; alternativa por menu acessível ao arraste. | [SPEC-48](../sdd/48-quadro-tarefas-dependencias.md) |

**Total:** 172 elementos identificados. Elementos internos do motor e agentes são componentes funcionais, não necessariamente controles visuais.

As quatro stories da spec dona cobrem o elemento e sua integração. Em elementos reutilizáveis, o aceite é do contrato, estados e interação; a spec da página continua responsável pela jornada de negócio. Essa separação evita duplicar implementação ou inflar pontos do mesmo trabalho.
