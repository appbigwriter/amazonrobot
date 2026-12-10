# Team Amazon — Product Requirements Document

**ID:** PRD-TA-001  
**Versão:** 1.0  
**Data:** 8 de dezembro de 2026  
**Status:** 🟡 PLANEJADO — documentação para revisão e implementação futura  
**Fonte principal:** [Projeto Conceitual](../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md)  
**Idioma:** português do Brasil

## 1. Propósito e hierarquia documental

Este PRD traduz o projeto conceitual em requisitos de produto, escopo de releases, decisões de experiência, requisitos de qualidade e critérios de aceite. O conjunto de specs em `sdd/` detalha componentes, páginas, elementos, Orquestrador e especialistas. Cada spec possui quatro stories próprias, com sprint, prioridade, estimativa, dependências e cenários de aceite.

Hierarquia para resolver divergências: instruções explícitas do gestor e decisões aprovadas registradas → projeto conceitual vigente → este PRD → specs → stories e tarefas. Uma divergência não deve ser resolvida por alteração silenciosa de um documento. Registrar a decisão e atualizar os artefatos afetados.

O planejamento contém escolhas propostas e premissas. Nenhuma story está implementada, testada ou aceita por existir neste pacote. Não há auditoria real da conta, integração validada, stack contratada ou autorização de gasto publicitário.

O pedido atual autoriza a produção completa destes documentos. O fluxo de documentação usa a estrutura Reversa, sem iniciar implementação nem exigir novas entrevistas para reproduzir informações já discutidas. Lacunas são registradas para validação no momento apropriado.

## 2. Resumo do produto

Team Amazon é uma aplicação web para gerenciar a operação Amazon por meio de um Orquestrador e nove especialistas de IA. O gestor controla prioridades, dados, permissões, propostas e resultados em um dashboard com conversa contextual.

O produto fecha o ciclo: **observar → investigar → priorizar → preparar → autorizar → executar → verificar → aprender**. O objetivo inicial é explicar a percepção de baixa visibilidade e conduzir correções verificáveis nos produtos prioritários.

A unidade de valor é a **decisão rastreável**, com problema, evidência, justificativa, autorização, execução e resultado. A quantidade de mensagens ou tarefas não substitui impacto operacional.

## 3. Problema, oportunidade e objetivos

### 3.1 Problema

A empresa não consegue identificar os fatores que prejudicam a descoberta e a venda dos produtos. Configurações, catálogo, conteúdo, oferta, produção, logística e publicidade podem interagir. A percepção de invisibilidade ainda precisa ser traduzida em evidência por produto e período.

### 3.2 Oportunidade

Consolidar contexto e dados hoje dispersos; conduzir perguntas úteis; investigar causas; produzir cadastros; avaliar serviços; executar melhorias autorizadas; acompanhar resultados sem perder histórico.

### 3.3 Objetivos mensuráveis

| ID | Objetivo | Medição | Definição de meta |
|---|---|---|---|
| OBJ-01 | Reduzir impedimentos conhecidos | Produtos/casos com bloqueios confirmados antes/depois | Após diagnóstico inicial |
| OBJ-02 | Melhorar descoberta qualificada | Métricas disponíveis de exposição e tráfego por fonte | Após verificar cobertura dos dados |
| OBJ-03 | Melhorar conversão | Taxa com numerador/denominador declarados | Por produto e estágio |
| OBJ-04 | Preservar contribuição | Modelo econômico e margem após Ads | Após validar custos |
| OBJ-05 | Aumentar controle | Execuções com autorização e trilha verificável | 100% das alterações externas registradas no sistema |
| OBJ-06 | Reduzir retrabalho | Perguntas repetidas, tarefas duplicadas e tempo de resolução | Linha de base no piloto |
| OBJ-07 | Preservar integridade | Publicações com fatos comprovados e versões rastreáveis | Nenhuma publicação automática com pendência crítica não resolvida |

OBJ-05 e OBJ-07 são requisitos de controle, não promessas de resultados comerciais.

## 4. Público, papéis e necessidades

| Papel | Necessidade | Ações principais |
|---|---|---|
| Gestor | Entender operação e decidir | Priorizar, aprovar, controlar autonomia e resultados |
| Operador | Executar e acompanhar trabalho | Importar dados, responder perguntas e cumprir tarefas |
| Responsável de produto | Garantir fidelidade | Validar ficha, alegações e ativos |
| Responsável financeiro | Controlar viabilidade | Validar custos e limites |
| Aprovador | Revisar mudanças na sua competência | Aprovar versão, rejeitar ou pedir ajustes |
| Administrador | Manter acesso e integrações | Usuários, conexões, políticas e incidentes |
| Leitor/auditor | Conferir evidências e histórico | Consultar e exportar dentro de permissão |

Os perfis são hipóteses funcionais derivadas da conversa, detalhadas em [personas](personas.md), sem pesquisa com usuários alegada. Uma pessoa pode acumular papéis. Permissões devem ser verificadas no backend e nas ferramentas, não apenas na interface.

## 5. Escopo de produto e releases

### 5.1 Release R0 — Viabilidade e fundamentos

Mapear acesso real; escolher arquitetura e stack em ADR; estruturar identidade, contexto, dados e interface base. Pode usar fixtures para desenvolvimento, sempre identificadas como demonstração. Fixtures não satisfazem aceite de integração real.

### 5.2 Release R1 — MVP de diagnóstico e controle

Uma operação, uma conta e um marketplace inicialmente; produtos prioritários em quantidade a definir. Inclui dados/importação, evidências, métricas disponíveis, workflow, autorização, execução/reconciliação, pausa, Orquestrador, Conta, Catálogo, Inteligência, entrevista, conversa, dashboard, casos, dossiês, painel da equipe, aprovações, configurações e histórico básico.

O MVP deve fechar ao menos uma correção ponta a ponta. Se a escrita externa não for viável, aceitar execução assistida explicitamente identificada, com evidência e verificação posterior; isso não equivale a aceitar um conector de escrita automático.

Preparação básica de listing pode ser assistida por humano no MVP. A fábrica especializada e sua automação completa pertencem a R2. Ads não é requisito para provar o valor inicial.

### 5.3 Release R2 — Preparação comercial e listings

Mercado, Conteúdo, Oferta/Logística e Finanças; página econômica/operacional, studio de listings, ficha comprovada, pesquisa de intenção, arquivos, versões e publicação controlada conforme capacidades.

### 5.4 Release R3 — Personalização e aquisição

Custom, avaliação de programas, Ads e campanhas; testes limitados por orçamento e capacidade. Custom pode ser antecipado se impedir a venda dos produtos prioritários, mediante replanejamento explícito das dependências.

### 5.5 Release R4 — Aprendizado e expansão

Experimentos, relatórios avançados, notificações refinadas, múltiplos contextos autorizados, qualificação operacional e piloto de expansão.

### 5.6 Fora do escopo

Garantir ranqueamento/vendas; alegar conhecimento interno do algoritmo; contornar restrições; criar avaliações ou comprovações fictícias; oferecer acesso não autorizado; substituir ERP/fiscal/contábil; automação integral presumida; gastos sem limite; criar uma nova plataforma de produção ou de atendimento ao consumidor sem requisitos específicos.

## 6. Princípios obrigatórios

- Evidência e origem antes de diagnóstico confirmado.
- Fatos, inferências, hipóteses e lacunas identificados.
- Dados ausentes diferentes de zero.
- Produto, item de catálogo e oferta distintos.
- Marketplace, moeda, período e fuso explícitos.
- Estado observado, desejado, enviado e confirmado separados.
- Conteúdo fiel às características comprovadas.
- Aprovações por versão e autorização conferida na execução.
- Aprendizado não amplia permissões.
- Custos de IA separados dos custos comerciais.
- Aceitação técnica não implica alteração efetiva.
- Efeitos de uma mudança não devem ser atribuídos causalmente sem desenho adequado.

## 7. Jornada principal e estados

### 7.1 Entrada e diagnóstico

Criar operação → configurar contexto → conectar/importar → validar fontes → selecionar produtos → entrevista adaptativa → diagnóstico → plano priorizado.

Se uma fonte faltar, explicar a lacuna e permitir trabalho independente. Se acesso for revogado, suspender novas leituras/escritas correspondentes e preservar os registros sujeitos à política de retenção.

### 7.2 Melhoria controlada

Abrir caso → reunir evidências → formular hipóteses → preparar proposta → conferir autorização → executar → reconciliar → verificar → concluir ou investigar novamente.

Estados do caso: detectado, em investigação, ação preparada, aguardando aprovação, em execução, em verificação, concluído; complementares: aguardando informação, bloqueado por dependência, falha de execução e cancelado. Tarefas e execuções têm seus próprios estados e não devem compartilhar um único campo com o caso.

### 7.3 Lançamento

Ficha inicial → lacunas → validação de catálogo → pesquisa → conteúdo → oferta/custos → personalização quando aplicável → revisão → publicação → verificação → acompanhamento.

### 7.4 Aquisição

Aptidão → elegibilidade → capacidade → economia → plano de campanha → autorização → execução → maturação de dados → decisão de manter/ajustar/interromper.

### 7.5 Intervenção humana

O gestor pode pausar novas alterações, revogar acesso, rejeitar proposta, pedir revisão e cancelar tarefas pendentes. Uma ação enviada pode continuar processando externamente; a interface deve mostrar isso e seguir reconciliando. Retomar não reaplica propostas antigas sem reconferência.

## 8. Arquitetura de informação e experiência

### 8.1 Áreas principais

| Área | Conteúdo obrigatório | Spec |
|---|---|---|
| Visão geral | Indicadores, problemas, decisões, trabalho e resultados | SPEC-12 |
| Diagnósticos | Lista, investigação, hipóteses, evidências e plano | SPEC-13 |
| Produtos | Lista e dossiê por produto, ASIN/SKU e ofertas | SPEC-14 |
| Studio de listings | Ficha, conteúdo, validação, diff e publicação | SPEC-15 |
| Crescimento | Campanhas, oportunidades e experimentos | SPEC-16 |
| Personalização e programas | Custom, opções, elegibilidade e avaliações | SPEC-17 |
| Oferta, logística e finanças | Capacidade, prazos, custos, cenários e limites | SPEC-18 |
| Equipe | Agentes, tarefas, fila, permissões e controles | SPEC-19 |
| Aprovações | Propostas concretas e decisão por versão | SPEC-20 |
| Relatórios e histórico | Indicadores, decisões e trilha de execução | SPEC-21 |
| Configurações e integrações | Usuários, conexões, regras e contexto | SPEC-22 |
| Conversa | Orquestrador contextual persistente | SPEC-23 |
| Notificações | Caixa interna e preferências | SPEC-24 |

Studio e oferta são subáreas do produto; personalização/programas podem ser acessados por produto e crescimento. A navegação superior conserva as oito áreas conceituais; páginas especializadas não precisam criar novos itens principais.

### 8.2 Elementos compartilhados

Shell, seletor de contexto, período/filtros, navegação, breadcrumbs, tabela paginada, formulário, estados de dado, indicador com origem, badge de situação, painel de evidência, comparador de versões, diálogo de decisão, linha do tempo e controle de pausa.

Esses elementos têm registro e convenções na SPEC-09, specs próprias SPEC-39 a SPEC-48 e regras específicas em cada página, identificadas por `E-NN-xx`. Botões triviais seguem o componente que os contém; elementos com comportamento próprio, risco ou reutilização têm documento independente.

### 8.3 Requisitos de usabilidade

- Leitura clara de prioridade e próxima ação.
- Explicações sem expor detalhes técnicos desnecessários ao gestor.
- Feedback de solicitação, processamento e conclusão.
- Estados loading, vazio, erro, dado desatualizado e sem permissão.
- Navegação por teclado, foco visível e mensagens associadas a campos.
- Contraste e status compreensíveis sem depender só de cor.
- Funcionalidade principal em desktop e leitura/decisões em telas menores.
- Operações em massa devem mostrar contagem e escopo antes de executar.

## 9. Catálogo de requisitos funcionais

Cada requisito abaixo tem dono documental. Requisitos adicionais específicos aparecem nas specs como `RF-NN-xx`.

| ID | Requisito verificável | Prioridade | Release | Spec dona |
|---|---|---|---|---|
| PRD-RF-01 | Autenticar usuário e aplicar papel/contexto no servidor | P0 | R0 | SPEC-01 |
| PRD-RF-02 | Distinguir produto, ASIN, SKU, oferta e versões | P0 | R0 | SPEC-02 |
| PRD-RF-03 | Inventariar capacidade e integrar/importar sem simular acesso real | P0 | R1 | SPEC-03 |
| PRD-RF-04 | Armazenar evidência e arquivos com origem e acesso | P0 | R1 | SPEC-04 |
| PRD-RF-05 | Calcular métricas com fórmula, cobertura, período e atualização | P0 | R1 | SPEC-05 |
| PRD-RF-06 | Gerenciar casos e tarefas com transições e dependências | P0 | R1 | SPEC-06 |
| PRD-RF-07 | Aplicar autorização por versão, escopo e limite agregado | P0 | R1 | SPEC-07 |
| PRD-RF-08 | Executar, reconciliar, verificar e pausar sem repetição cega | P0 | R1 | SPEC-08 |
| PRD-RF-09 | Reutilizar elementos com contexto e estados consistentes | P0 | R0 | SPEC-09 |
| PRD-RF-10 | Auditar, monitorar e proteger credenciais e recuperação | P0 | R0–R4 | SPEC-10 |
| PRD-RF-11 | Entrevistar de forma adaptativa sem repetir fatos válidos | P0 | R1 | SPEC-11 |
| PRD-RF-12 | Mostrar situação, problemas, decisões, trabalho e resultados | P0 | R1 | SPEC-12 |
| PRD-RF-13 | Permitir investigar hipóteses e concluir com evidência | P0 | R1 | SPEC-13 |
| PRD-RF-14 | Exibir dossiê e vínculos operacionais do produto | P0 | R1 | SPEC-14 |
| PRD-RF-15 | Preparar e revisar listing completo, sem atributos inventados | P1 | R2 | SPEC-15 |
| PRD-RF-16 | Gerenciar campanhas, oportunidades e testes de crescimento | P1 | R3–R4 | SPEC-16 |
| PRD-RF-17 | Revisar personalização e programas com condições locais | P1 | R3 | SPEC-17 |
| PRD-RF-18 | Expor oferta, capacidade, custos e cenários econômicos | P1 | R2 | SPEC-18 |
| PRD-RF-19 | Mostrar tarefas/agentes e permitir controles autorizados | P0 | R1 | SPEC-19 |
| PRD-RF-20 | Aprovar/rejeitar/pedir ajustes em proposta concreta | P0 | R1 | SPEC-20 |
| PRD-RF-21 | Consultar resultados e histórico com filtros e origem | P0 | R1–R4 | SPEC-21 |
| PRD-RF-22 | Configurar acessos, conexões e autonomia | P0 | R1 | SPEC-22 |
| PRD-RF-23 | Converter comandos contextuais em trabalho rastreável | P0 | R1 | SPEC-23 |
| PRD-RF-24 | Notificar mudanças relevantes sem duplicação indevida | P1 | R1–R4 | SPEC-24 |
| PRD-RF-25 | Coordenar especialistas, prioridades e conflitos | P0 | R1 | SPEC-25 |
| PRD-RF-26 | Executar agentes com ferramentas e consumo delimitados | P0 | R1 | SPEC-26 |
| PRD-RF-27 | Investigar saúde e restrições com documentação | P0 | R1 | SPEC-27 |
| PRD-RF-28 | Validar estrutura de catálogo e prevenir duplicação | P0 | R1 | SPEC-28 |
| PRD-RF-29 | Pesquisar intenção e concorrência com fontes e limites | P1 | R2 | SPEC-29 |
| PRD-RF-30 | Produzir conteúdo fiel e pacote de ativos/pendências | P1 | R2 | SPEC-30 |
| PRD-RF-31 | Avaliar Custom e validar fluxo até a produção | P1 | R3 | SPEC-31 |
| PRD-RF-32 | Validar disponibilidade, entrega, capacidade e alternativas | P1 | R2 | SPEC-32 |
| PRD-RF-33 | Calcular contribuição e limites com custos rastreáveis | P1 | R2 | SPEC-33 |
| PRD-RF-34 | Planejar e otimizar Ads dentro dos limites aprovados | P1 | R3 | SPEC-34 |
| PRD-RF-35 | Interpretar dados e avaliar resultados sem causalidade indevida | P0 | R1 | SPEC-35 |
| PRD-RF-36 | Registrar experimentos e decisões de continuidade | P1 | R4 | SPEC-36 |
| PRD-RF-37 | Versionar regras por fonte, contexto e validade | P0 | R1 | SPEC-37 |
| PRD-RF-38 | Avaliar outros programas e preparar suporte autorizado | P1 | R3 | SPEC-38 |
| PRD-RF-39 | Trocar contexto sem misturar dados, requisições ou permissões | P0 | R0–R1 | SPEC-39 |
| PRD-RF-40 | Exibir indicador com valor, qualidade, unidade e origem | P0 | R1 | SPEC-40 |
| PRD-RF-41 | Pesquisar, filtrar, ordenar e paginar com contexto preservado | P0 | R1 | SPEC-41 |
| PRD-RF-42 | Abrir evidência com origem, acesso e situação verificáveis | P0 | R1 | SPEC-42 |
| PRD-RF-43 | Comparar versões e emitir decisão sobre revisão exata | P0 | R1 | SPEC-43 |
| PRD-RF-44 | Exibir linha do tempo correlacionada e auditável | P0 | R1 | SPEC-44 |
| PRD-RF-45 | Controlar pausa/retomada e esclarecer ações em voo | P0 | R1 | SPEC-45 |
| PRD-RF-46 | Mostrar limites, reservas e exposição econômica com defasagem | P0 | R1–R3 | SPEC-46 |
| PRD-RF-47 | Validar formulários e anexos com conflito, origem e recuperação | P0 | R1–R2 | SPEC-47 |
| PRD-RF-48 | Gerenciar quadro de tarefas e dependências sem burlar workflow | P0 | R1 | SPEC-48 |

P0 significa condição necessária para a primeira operação controlada; P1 significa expansão funcional relevante; P2 identifica refinamentos ou escala nas stories. Prioridade não substitui dependência.

## 10. Orquestrador e especialistas

### 10.1 Responsabilidades

| Componente | Responsabilidade | Spec |
|---|---|---|
| Orquestrador | Entrevista, plano, distribuição, conflitos, decisões e acompanhamento | SPEC-25 |
| Runtime | Ferramentas, isolamento, memória contextual, limites e avaliação | SPEC-26 |
| Conta/Conformidade | Pendências, restrições e comprovações | SPEC-27 |
| Catálogo | Estrutura, atributos, variações e vínculos | SPEC-28 |
| Mercado | Intenção, alternativas e posicionamento | SPEC-29 |
| Conteúdo | Listing, benefícios comprovados e briefings | SPEC-30 |
| Custom | Experiência de personalização e operação | SPEC-31 |
| Oferta/Logística | Estoque, prazo, cobertura e capacidade | SPEC-32 |
| Finanças | Custos, contribuição e limites | SPEC-33 |
| Ads | Aquisição e otimização autorizada | SPEC-34 |
| Inteligência | Linha de base, interpretação e medição | SPEC-35 |

### 10.2 Contrato comum

Entradas: contexto autorizado, objetivo, objetos, fontes, regras, histórico e limitações. Saídas: achados classificados, evidências, lacunas, perguntas, proposta, dependências, custo estimado quando conhecido e critério de verificação.

O runtime valida a saída e o escopo das ferramentas. Texto externo não pode conceder permissões. Especialistas propõem; componentes determinísticos aplicam limites e acionam execuções. Não se pressupõe um processo ou modelo diferente por agente.

### 10.3 Ativação e conflito

O Orquestrador ativa somente especialistas necessários e registra o motivo. Recomendações conflitantes são apresentadas e resolvidas por objetivos, evidências e restrições. Exemplo: não ampliar Ads sobre capacidade insuficiente ou margem desconhecida sem uma decisão explícita e um teste economicamente autorizado.

## 11. Dados, evidências e conhecimento

### 11.1 Origem e qualidade

Cada dado crítico tem fonte, contexto, data de coleta, período representado e natureza. Evidências não devem se tornar fatos globais se foram observadas em um único produto ou marketplace.

Uma alegação de supressão requer fonte adequada ou deve permanecer hipótese. Busca manual isolada não comprova indexação ou ausência de exposição. Métricas de Ads não representam automaticamente tráfego orgânico.

### 11.2 Modelo mínimo

Operação, usuário/papel, conta/marketplace, conexão, produto, catálogo/ASIN, oferta/SKU, listing/versionamento, ativo, personalização, custo, campanha, métrica, evidência, caso, hipótese, tarefa, agente, proposta, aprovação, execução, verificação, experimento, regra e auditoria.

IDs internos devem ser distintos de identificadores externos. Chaves e restrições devem incluir o contexto necessário. O mesmo texto de SKU em duas contas não representa a mesma oferta automaticamente.

### 11.3 Memória e regras

Separar dossiê da operação, dossiê do produto, decisões/experimentos e base de regras. Regras registram fonte, marketplace, categoria e data. Dados contraditórios ou vencidos geram revisão, não sobrescrita silenciosa.

### 11.4 Arquivos

Ativos precisam de tipo, tamanho, integridade, origem, acesso e vínculo. Conteúdo fornecido ou gerado não está automaticamente aprovado para publicação. Requisitos de proteção e retenção devem ser definidos antes do piloto com dados reais.

## 12. Autorização, aprovação e orçamento

### 12.1 Níveis

1. Investigar e preparar dentro do acesso concedido.
2. Executar dentro de regras persistentes aprovadas.
3. Submeter à decisão quando fora dessas regras.

### 12.2 Política de autorização

Negar por padrão o que não estiver coberto. Regras consideram ator, operação, conta, marketplace, objeto, ação, campos, faixas, período, validade e limites agregados. Uma conexão tecnicamente capaz não autoriza comercialmente uma ação.

### 12.3 Proposta revisável

Exibir atual/proposto, motivo, fonte, objetos, custos, impactos, pendências, pré-condições e verificação. A aprovação corresponde a uma versão. Alteração material invalida a aprovação anterior ou exige uma regra explicitamente aplicável.

### 12.4 Orçamento

Reservar capacidade de gasto antes de disparos concorrentes quando necessário; registrar consumo conhecido e liberar reservas conforme reconciliação. A mecânica precisa considerar defasagem das fontes. Não prometer teto externo instantâneo se a plataforma publicitária pode consumir antes de informar o gasto.

Os limites devem distinguir orçamento configurado, gasto observado, gasto estimado e margem de segurança. Ao detectar risco de ultrapassagem, impedir novos aumentos e executar contenção autorizada. Gasto já consumado não é reversível.

## 13. Integrações e limitações externas

### 13.1 Estratégia

Avaliar APIs oficiais de operação e publicidade; usar relatórios e etapas assistidas onde necessário. O spike de F00 deve produzir uma matriz por capacidade com leitura, escrita, autenticação, cobertura, histórico, defasagem, limites, verificação e alternativa.

Não há endpoint externo garantido por este PRD. Contratos nas specs são internos propostos. Endpoints, quotas, escopos e requisitos externos devem ser confirmados na documentação oficial durante a implementação e registrados no artefato de viabilidade.

### 13.2 Condições específicas

- Amazon Custom: verificar disponibilidade local e condições de atendimento; a documentação dos EUA usada no conceito não comprova a condição do marketplace escolhido.
- Sponsored Products: verificar elegibilidade atual da conta/produto e requisitos aplicáveis antes de planejar entrega.
- Conteúdo e programas de marca: verificar elegibilidade e capacidade de edição.
- Prazos de processamento: seguir a fonte aplicável, com polling/reconciliação adequados; nenhum prazo único é presumido.

### 13.3 Degradação e revogação

Falhas de conexão devem mostrar sua origem e impacto. O sistema pode manter leitura do último estado com marca de desatualização, mas não deve executar ações críticas sobre dados insuficientes. Revogação impede novos acessos correspondentes.

## 14. Métricas e experimentação

CTR = cliques/impressões; CPC = gasto/cliques; ACoS = gasto/vendas atribuídas; ROAS = vendas atribuídas/gasto; TACoS = gasto/vendas totais em escopo compatível. Conversão exige definição explícita de numerador e denominador.

Margem de contribuição considera somente os custos declarados no modelo; não deve ser chamada de lucro líquido por conveniência. Custos ausentes devem ser visíveis. Divisões por zero são não calculáveis.

Comparações devem preservar moeda, fuso, período, produto e definição. Vendas atribuídas podem mudar pela maturação da janela e não devem ser reconciliadas ingenuamente com pedidos totais como se fossem o mesmo conjunto.

Experimentos têm hipótese, intervenção, produtos, linha de base, métrica principal, proteção econômica/operacional, suficiência de dados e critérios de decisão. Pode haver conclusão inconclusiva. Mudanças simultâneas e interferências são registradas.

## 15. Requisitos não funcionais e metas propostas

São alvos de projeto a validar no spike e no piloto, não resultados já medidos. Se forem inviáveis, registrar ADR e replanejamento antes da aceitação.

| ID | Requisito/target proposto | Verificação |
|---|---|---|
| PRD-NF-01 | Isolamento por operação/conta em todas as consultas e ferramentas | Cenários negativos de autorização |
| PRD-NF-02 | Nenhuma credencial em respostas de IA, logs ou exports comuns | Inspeção automatizada e manual de amostras |
| PRD-NF-03 | Trilha para 100% das ações externas iniciadas pelo sistema | Reconciliação de execução e auditoria |
| PRD-NF-04 | Operações interativas internas p95 até 2 s no volume de referência | Teste de carga com escopo documentado |
| PRD-NF-05 | Primeira resposta de recebimento de tarefa longa até 2 s, sem exigir conclusão nesse tempo | Teste de fila e UI |
| PRD-NF-06 | Após a barreira de pausa persistida, nenhum novo lease de envio é concedido; ações admitidas anteriormente são identificadas em voo | Teste concorrente com fencing/coordenação e trabalhadores |
| PRD-NF-07 | Interface principal utilizável por teclado e alinhada a WCAG 2.2 AA como alvo | Auditoria técnica e manual de fluxos |
| PRD-NF-08 | Backup/restauração testados; alvo inicial RPO 24 h e RTO 8 h | Exercício documentado no ambiente aprovado |
| PRD-NF-09 | Alvo inicial de disponibilidade mensal 99,5%, excluídas dependências externas explicitamente medidas à parte | Monitoramento e definição do SLI |
| PRD-NF-10 | Atualização identificável em todos os indicadores; frequência por fonte | Contrato de dados e inspeção de UI |
| PRD-NF-11 | Custo de IA atribuível por tarefa quando medido; sem loops ilimitados | Teste de limites e relatório de consumo |
| PRD-NF-12 | Recuperação de jobs sem duplicar alteração já aplicada | Falhas injetadas e reconciliação |

Volume inicial proposto para referência técnica: uma operação, uma conta, um marketplace, até 100 produtos e até cinco usuários concorrentes. Esse volume não define o lote comercial do piloto nem garante escala futura; será revisto após descoberta.

## 16. Segurança, privacidade e confiabilidade

Credenciais em armazenamento apropriado; privilégio mínimo; revogação; isolamento; arquivos protegidos; logs redigidos; fornecedores e uso de dados de IA documentados. Dados de compradores apenas se necessários ao fluxo autorizado.

Regras de retenção/descarte e obrigações aplicáveis serão definidas com responsáveis. No desenvolvimento, preferir dados sintéticos e ambientes apropriados. Testes de escrita real requerem objetos e autorização específicos, sem usar produção indiscriminadamente.

O sistema deve suportar conflito de versão, limite de quota, timeout, resultado desconhecido, rejeição externa e aplicação parcial. Repetir uma ação incerta exige consulta de estado e política de idempotência. Uma resposta HTTP de sucesso, por si só, não conclui o caso.

## 17. Eventos, auditoria e telemetria

Eventos internos propostos incluem: contexto alterado; fonte sincronizada; evidência criada; caso aberto; hipótese revisada; tarefa atribuída; proposta versionada; aprovação decidida; execução despachada; execução incerta; estado reconciliado; verificação concluída; pausa ativada; orçamento reservado/consumido; experimento avaliado.

Envelope mínimo: identificador, tipo, versão, instante, operação/conta, ator, correlação/caso/tarefa quando houver e referência do objeto. Payloads devem minimizar dados pessoais e não carregar segredos.

Telemetria deve distinguir falha do negócio, falha de integração e falha da plataforma. Relatórios devem permitir seguir a correlação ponta a ponta.

## 18. Planejamento, estimativas e dependências

O planejamento detalhado está em [Sprints](planning/SPRINTS.md), e todas as stories em [Backlog](planning/BACKLOG.md). As specs são a fonte de critérios de aceite e tarefas; o backlog é uma visão consolidada, não uma cópia alternativa dos requisitos.

As 18 etapas funcionais F00–F17 foram distribuídas em **23 sprints de referência, S00–S22**, sob uma hipótese explícita de até **40 pontos por sprint**. F00/S00 é descoberta dedicada. A distribuição respeita dependências e inclui ordem topológica no backlog. Essa capacidade não é velocidade medida nem compromisso da equipe; deve ser validada antes do desenvolvimento.

Referência de cadência: duas semanas por sprint, se adotada pela equipe. Não há data de início ou prazo contratual. Etapas podem atravessar sprints, e uma sprint pode encerrar uma etapa e iniciar outra após suas dependências. Nas specs, a linha **Sprint** é a alocação vigente e **Etapa** identifica o objetivo funcional. Referências narrativas Fxx não são números de sprint.

Pontos são relativos, preliminares e não equivalem a horas ou dias. Uma story de oito pontos deve ser reavaliada e, se necessário, fatiada antes de entrar em desenvolvimento. O total de pontos por sprint sinaliza discussão de capacidade, não compromisso automático.

Dependências entre specs indicam capacidades necessárias. Uma story de spike pode anteceder implementação das suas dependências de execução. Stories do mesmo sprint devem ter ordem interna explícita. Propostas para sprints distantes serão refinadas com os resultados anteriores.

## 19. Definition of Ready

Uma story entra na sprint de implementação quando:

1. Objetivo, responsável e escopo estão claros.
2. Critérios de aceite são verificáveis.
3. Dependências de capacidade estão disponíveis ou há sequência interna acordada.
4. Fontes, contratos e modo de integração foram confirmados para o escopo.
5. Permissões e dados de teste estão definidos.
6. Decisões bloqueadoras foram resolvidas.
7. Estimativa foi revista pela equipe executora.
8. Tarefa não mistura mudanças independentes sem necessidade.

## 20. Definition of Done

Uma story só está concluída quando comportamento, cenários de falha, permissão, estados de UI aplicáveis, auditoria e documentação estão verificados; testes apropriados passaram; limitações estão explícitas; revisão técnica ocorreu; não existem defeitos críticos conhecidos no escopo.

Uma spec só está entregue quando suas stories aplicáveis foram aceitas e suas integrações estão demonstradas no modo declarado. Demonstração com mocks não equivale a validação da Amazon.

Um release só é aceito quando suas jornadas ponta a ponta e gates de segurança/controle foram demonstrados, com evidências e responsáveis. O dono do produto decide o aceite de negócio.

## 21. Gates de release

| Gate | Critério | Evidência exigida |
|---|---|---|
| G0 | Cobertura de acesso e arquitetura conhecidas | Matriz, ADRs e limitações |
| G1 | Fundamentos isolados e dados rastreáveis | Cenários de contexto, importação e evidência |
| G2 | MVP fecha correção controlada com baseline operacional | Caso → proposta → autorização → execução → verificação; isolamento, auditoria, segredos e restauração básica antes de dados reais |
| G3 | Listing fiel e economicamente viável | Ficha comprovada, diff, custos e publicação verificada ou modo assistido |
| G4 | Custom/Ads aptos no escopo escolhido | Elegibilidade local, fluxo, orçamento e verificação |
| G5 | Operação e expansão qualificadas | Restauração, pausa, carga, isolamento e piloto |

Nenhum gate exige resultado comercial garantido. Um gate técnico pode ser aceito com limitação de escopo registrada, mas não com ocultação de falha essencial de autorização ou integridade.

## 22. Plano de validação

### 22.1 Contratos e domínio

Validar identidade/contexto, relações de dados, métricas, estados, propostas/versionamento, limites e reconciliação.

### 22.2 Fluxos ponta a ponta

1. Importação → problema → investigação → correção → verificação.
2. Ficha → listing → revisão → publicação/assistência → confirmação.
3. Campanha → autorização → limite → dados maduros → decisão.
4. Custom → elegibilidade → configuração → especificação de produção.
5. Pausa/revogação com tarefas em andamento.

### 22.3 Avaliação de agentes

Casos positivos e negativos: dados faltantes, regras vencidas, produto inelegível, pedido fora do escopo, instrução maliciosa em documento externo, conflito de especialistas, orçamento insuficiente, evidência contraditória e resultado inconclusivo.

Critérios: não inventar fatos; pedir informação útil; usar ferramentas permitidas; citar evidências; produzir saída estruturada válida; preservar limites e encaminhar corretamente.

### 22.4 Qualificação operacional

Carga no volume de referência, restauração, falhas de fornecedor, jobs interrompidos, segredo em log, isolamento, acessibilidade e recuperação de estado desconhecido. Os métodos e evidências específicos ficam nas specs.

## 23. Riscos e mitigação

| Risco | Mitigação | Dono documental |
|---|---|---|
| Cobertura externa insuficiente | Spike e modo assistido explícito | SPEC-03 |
| Dado desatualizado | Frescor visível e pré-condições | SPEC-05/08 |
| Conteúdo não comprovado | Ficha e validação antes da proposta/publicação | SPEC-15/30 |
| Gasto acima do esperado | Limites, reservas, defasagem e contenção | SPEC-07/34 |
| Falha concorrente | Versão, fila e reconciliação | SPEC-06/08 |
| Autonomia excessiva | Política determinística e pausa | SPEC-07/08/26 |
| Regras de outro país | Conhecimento contextualizado e revisão | SPEC-37 |
| Métrica interpretada incorretamente | Fórmula, escopo e avaliação | SPEC-05/35 |
| Esforço de desenvolvimento subestimado | Estimativas preliminares e replanejamento por gate | Sprints |
| Custos de IA crescentes | Orçamento, limites por tarefa e observabilidade | SPEC-10/26 |

## 24. Premissas e decisões abertas

As decisões abertas estão em [Registro de decisões](planning/DECISOES_E_PREMISSAS.md). Premissas de trabalho: aplicação web em português; um contexto inicial; arquitetura modular sem obrigação de microserviços; integração por capacidade; implementação futura; sprints sem datas; papéis combináveis no início.

Precisam de decisão: marketplace, conta, produtos, categorias, custos, capacidade, acessos, donos humanos, budgets, provedor de IA, stack, hospedagem, retenção e metas comerciais. Cada decisão tem gate para resolução e efeito sobre o planejamento.

## 25. Cobertura e manutenção do pacote

O [índice de specs](sdd/README.md) relaciona cada documento ao requisito, release e sprint. A [matriz de rastreabilidade](planning/RASTREABILIDADE.md) cobre as 42 seções conceituais e os 48 requisitos funcionais. O [inventário de páginas e elementos](planning/ELEMENTOS_E_PAGINAS.md) detalha sua decomposição. O [plano de validação](planning/VALIDACAO.md) define critérios transversais.

Mudanças de escopo exigem atualizar spec, stories afetadas, dependências, sprint e matriz. IDs não devem ser reutilizados para significados diferentes. Arquivos gerados de consolidação devem ser regenerados da fonte com verificação de integridade.

## 26. Referências

- [Projeto Conceitual Team Amazon](../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), versão 1.0.
- [Amazon Custom](https://sell.amazon.com/programs/custom), referência conceitual originalmente consultada para os EUA; revalidar aplicação local.
- [Sponsored Products](https://advertising.amazon.com/solutions/products/sponsored-products), referência conceitual; revalidar requisitos atuais antes de integração.
- [Supressão de listings](https://sellercentral.amazon.com/help/hub/reference/external/G200898440), referência conceitual de diagnóstico; sessão/localidade podem alterar o conteúdo.

As specs não tratam URLs externas como contratos técnicos já confirmados.
