# Team Amazon — Decisões, premissas e bloqueios

**Status:** 🟡 FASE 0 PARAMETRIZADA PARA PILOTO (ver [FASE_0_PILOTO.md](FASE_0_PILOTO.md))
**Data:** 9 de dezembro de 2026

## 1. Uso do registro

Este registro permite concluir a documentação sem inventar respostas sobre a operação. Uma questão aberta bloqueia somente as stories que dependem dela. Deve ser resolvida antes da entrada dessas stories na sprint, e não usada para impedir trabalho independente.

Uma decisão aprovada deve registrar responsável, data, alternativas, justificativa e artefatos afetados. Não há aprovações implícitas por silêncio.

## 2. Decisões de desenho adotadas para planejar

| ID | Decisão proposta | Justificativa | Revisão |
|---|---|---|---|
| DEC-01 | Aplicação web em português | Dashboard e conversa acessíveis à equipe | Antes de iniciar UI |
| DEC-02 | Uma operação/conta/marketplace no piloto | Reduzir escopo e fechar ciclo de valor | Gate G0 |
| DEC-03 | Dez papéis de IA: Orquestrador e nove especialistas | Preservar separação funcional do conceito | Após avaliação do MVP |
| DEC-04 | Especialidades podem compartilhar runtime/modelos | Evitar arquitetura distribuída sem necessidade | ADR de arquitetura |
| DEC-05 | Negar execução não autorizada por padrão | Controle previsível | Antes de ferramentas de escrita |
| DEC-06 | Integração por capacidade, com modo assistido | Cobertura externa ainda desconhecida | Spike F00 |
| DEC-07 | Aprovação por versão e reconferência antes do despacho | Evitar execução de proposta alterada | SPEC-07/08 |
| DEC-08 | Evidência e verificação são entidades próprias | Rastreabilidade e reconciliação | Modelagem |
| DEC-09 | Dezoito etapas F00–F17 distribuídas em 23 sprints S00–S22 | Separar objetivos funcionais da alocação de capacidade | A cada planejamento |
| DEC-10 | Quatro stories por spec nesta versão | Cobertura uniforme de capacidade, UI/fluxo, controle e validação sem duplicar story entre arquivos | Refinamento antes da execução |
| DEC-11 | Elementos relevantes identificados dentro da spec dona | Evitar duplicação de regras de cada botão | Evolução do design system |
| DEC-12 | Fontes externas não são contratos internos | Mudanças de API não redefinem o domínio | Spike e integração |
| DEC-13 | Hipótese de até 40 pontos por sprint, com S00 dedicado à descoberta | Rebalancear a carga preservando dependências; não representa velocidade medida | Substituir pela capacidade da equipe antes da execução |

Essas decisões são propostas técnicas/documentais. Não representam contratação, aceite comercial, comprovação de acesso ou autorização para gasto.

## 3. Questões abertas

| ID | Questão | Quem deve resolver | Gate/prazo lógico | Efeito se não resolvida |
|---|---|---|---|---|
| AB-01 | Conta e marketplace iniciais | Gestor | G0/F00 | Sem validação de integração real |
| AB-02 | Produtos e categorias prioritários | Gestor/operador | Antes da importação piloto | Fixtures apenas; diagnóstico real pendente |
| AB-03 | Acessos e autorização de leitura/escrita | Gestor/admin | Spike F00 e antes da escrita | Modo assistido ou escopo reduzido |
| AB-04 | Relatórios e histórico disponíveis | Operador/Inteligência | F02–F03 | Métricas e diagnóstico limitados |
| AB-05 | Marca, identificadores e programas ativos | Produto/gestor | Antes de Catálogo/Conteúdo | Elegibilidade em aberto |
| AB-06 | Necessidade real de personalização | Produto/produção | Antes do planejamento de Custom | Configuração Custom não entra em execução |
| AB-07 | Capacidade e prazos de produção/expedição | Operação | Antes de ampliar demanda | Campanha não pode assumir capacidade |
| AB-08 | Custos, tributos e tratamento de devoluções | Financeiro | Antes de limites econômicos | Margem permanece estimada/incompleta |
| AB-09 | Aprovadores e competências | Gestor | Antes de ações externas | Negar despacho sem regra válida |
| AB-10 | Budget de Ads e tolerância a testes | Gestor/financeiro | Antes de F12 | Nenhum gasto publicitário iniciado |
| AB-11 | Budget de IA/infraestrutura | Gestor | ADR e antes do piloto | Sem compromisso de provedor/custo |
| AB-12 | Stack, hospedagem e provedores | Responsável técnico | F00/F01 | Implementação não inicia sem decisão suficiente |
| AB-13 | Frequência e limites das sincronizações | Técnico/gestor | Após matriz de capacidades | Frescor deve continuar explícito |
| AB-14 | Retenção, exclusão, uso de dados por provedores | Gestor/responsável competente | Antes de dados reais | Usar dados sintéticos |
| AB-15 | Canais, horários e destinatários de notificações | Gestor | Antes de canal externo | Somente caixa interna autorizada |
| AB-16 | Volume real e concorrência | Técnico/gestor | Antes de teste de carga | Alvo inicial é apenas proposta |
| AB-17 | Metas comerciais | Gestor/financeiro | Após linha de base | Sem promessas numéricas |
| AB-18 | Equipe, capacidade e cadência | Responsável de entrega | Antes de calendário de execução | Sprints permanecem sequência sem datas |
| AB-19 | Ambiente/objetos para testes de escrita | Gestor/técnico | Antes de teste conectado | Teste com mock não libera produção |
| AB-20 | Requisitos legais/contratuais aplicáveis | Gestor/responsável competente | Antes do piloto | Gate de dados reais pendente |

## 4. Premissas que precisam de validação

- Existem dados suficientes para responder ao menos parte do diagnóstico.
- A empresa consegue fornecer comprovações dos produtos e custos.
- O acesso técnico pode ser obtido ou substituído por etapas assistidas úteis.
- Há um humano responsável por validar decisões comerciais.
- O benefício da plataforma justifica seu custo operacional.
- Cadência de duas semanas pode ser uma referência, mas não foi acordada.
- Capacidade de 40 pontos é somente um cenário de planejamento; equipe executora precisa validá-la e reestimar as stories.
- O volume de referência do PRD é apropriado para uma primeira qualificação, sujeito à revisão.

## 5. Bloqueios e tratamento

Para cada bloqueio registrar questão AB relacionada, stories afetadas, responsável, alternativa viável e decisão necessária. O dashboard futuro deve distinguir bloqueio externo, dependência técnica e falta de informação.

Em caso de mudança material, atualizar PRD/spec/story e planejamento. Não usar uma solução provisória para declarar entregue uma integração automática que permaneceu assistida.

## 6. ADRs a produzir na implementação

1. Arquitetura modular, stack e hospedagem.
2. Identidade, autorização e isolamento.
3. Integrações e autenticação externa.
4. Modelagem de versão, execução e reconciliação.
5. Armazenamento de evidências e retenção.
6. Runtime, provedores de IA e avaliação.
7. Modelo de orçamento e contenção com defasagem externa.
8. Observabilidade, recuperação e objetivos operacionais.

ADRs são entregas futuras do desenvolvimento. A lista não afirma que já foram decididos.
