# SPEC-01 — Identidade, acesso e contexto operacional

**Status:** 🟡 PLANEJADO — especificação para implementação futura.  
**Versão:** 1.0 · **Data:** 8 de dezembro de 2026.  
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 5, 6, 16.3, 24 e 32.  
**Dependências de capacidade:** Nenhuma.  
**Responsável de produto:** gestor da operação; responsável técnico a designar.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## Objetivo e resultado esperado

Garantir que cada pessoa ou agente opere na empresa, conta e marketplace corretos, com permissões verificadas no servidor. A troca de contexto deve ser visível e não transportar silenciosamente propostas ou autorizações de outra conta.

## Escopo e limites

Autenticação da aplicação, vínculos, papéis, contexto selecionado e revogação. Fora: escolher provedor de identidade e criar contas de vendedor na Amazon.

Tecnologia, credenciais e limites numéricos não confirmados são premissas a validar. Os contratos abaixo são internos propostos, não endpoints oficiais da Amazon. Nenhuma conexão ou alteração externa foi realizada na elaboração desta spec.

## Elementos e requisitos funcionais

| Elemento | Nome | Comportamento |
|---|---|---|
| E-01-01 | Seletor de contexto | Seleciona operação, conta e marketplace permitidos; mostra moeda e fuso; informa rascunhos não salvos. |
| E-01-02 | Matriz de acesso | Ler, preparar, aprovar, executar e administrar são competências distintas; papéis não concedem acesso a contas não vinculadas. |
| E-01-03 | Sessão e revogação | Sessão possui identidade e versão de acesso; revogação invalida próximas chamadas e tarefas ainda não despachadas. |

- **RF-01-01:** Toda entidade operacional exige vínculo explícito para leitura.
- **RF-01-02:** Visualizar não autoriza aprovar ou executar; agentes possuem identidade de serviço e escopo próprio.
- **RF-01-03:** Contexto ausente ou ambíguo bloqueia a ação. Troca de conta invalida seleções dependentes.
- **RF-01-04:** Auditoria identifica humano e agente quando há delegação.

## Contratos, entidades e estados

AccessContext = {operation_id, account_id, marketplace_id, user_id, permissions_version, currency, timezone}. O serviço resolve o contexto pela sessão e vínculos persistidos; IDs enviados pelo navegador não bastam. authorize(subject, action, resource, context) retorna allow/deny e reason_code. Estados de vínculo: invited, active, suspended, revoked. Estados de sessão: authenticated, expired, revoked.

Comandos devem carregar correlação, contexto autorizado e versão quando houver alteração concorrente. Respostas separam resultado, avisos e impedimentos. Datas de observação, envio e confirmação são distintas; a UI não pode inferir sucesso externo a partir de um resultado local.

## Erros e requisitos não funcionais

ACCESS_DENIED não revela existência de objeto de outra operação. SESSION_EXPIRED solicita autenticação preservando apenas rascunhos seguros. CONTEXT_CHANGED exige revalidar proposta.

Isolamento deve ser aplicado no backend e trabalhadores. Testar acesso direto por ID, buscas e exportações; ocultar botão não é controle suficiente. Não converter moedas automaticamente. Retentativa de autenticação não pode repetir ação comercial.

## Stories e alocação de sprint

Pontos são estimativas relativas preliminares, sem equivalência com horas ou compromisso de prazo. Dependências de capacidade precisam estar disponíveis antes do aceite da story, exceto spikes independentes. Dentro da mesma sprint, ordenar dependências antes de consumidoras.

### US-01-01 — Estabelecer sessão e operação

**Sprint:** S01
**Etapa:** F01
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** Nenhuma.

Como gestor, quero entrar na operação à qual pertenço para consultar dados com identidade verificável.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado usuário ativo vinculado à empresa, quando autenticar, então a sessão contém a operação permitida e gera evento de acesso.
- **Dado/Quando/Então — falha ou limite:** Dado usuário sem vínculo ou sessão expirada, quando consultar recurso, então recebe negativa sem dados da empresa.

**Tarefas técnicas:** Implementar adaptador de identidade; resolver vínculos no servidor; testar acesso por ID de outra operação.

**Evidência de entrega:** Registro de autenticação saneado e demonstração de isolamento entre operações de teste.

### US-01-02 — Selecionar conta e marketplace

**Sprint:** S01
**Etapa:** F01
**Prioridade:** P0  
**Pontos:** 3  
**Dependências:** US-01-01.

Como operador, quero selecionar conta e marketplace para trabalhar com o contexto correto.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dadas duas contas permitidas, quando trocar seletor, então consultas e filtros são refeitos e o cabeçalho atualiza moeda/fuso.
- **Dado/Quando/Então — falha ou limite:** Dado produto selecionado anteriormente, quando usá-lo após a troca, então bloqueia até nova seleção válida.

**Tarefas técnicas:** Criar estado de contexto; invalidar caches e seleções; vincular consultas e eventos ao escopo.

**Evidência de entrega:** Roteiro de troca sem vazamento de indicadores, filtros ou objetos.

### US-01-03 — Separar competências por papel

**Sprint:** S01
**Etapa:** F01
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-01-01.

Como administrador, quero conceder competências por papel para separar leitura, preparação, aprovação e execução.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado leitor, quando abrir proposta, então consulta o conteúdo mas não aprova nem executa.
- **Dado/Quando/Então — falha ou limite:** Dado usuário forjando chamada de aprovação fora do escopo, quando o servidor validar, então nega e audita.

**Tarefas técnicas:** Persistir vínculos e capacidades; validar no middleware e serviços; testar chamadas diretas.

**Evidência de entrega:** Matriz exercitada com leitor, operador e aprovador e negativas verificadas.

### US-01-04 — Revogar acesso e revalidar trabalho

**Sprint:** S01
**Etapa:** F01
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-01-02, US-01-03.

Como gestor, quero revogar um acesso para impedir novas ações dependentes dessa identidade.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dada revogação, quando ocorrer consulta ou despacho, então revalida versão de acesso e retém trabalho não autorizado.
- **Dado/Quando/Então — falha ou limite:** Dada ação já enviada externamente, quando revogar, então mantém reconciliação técnica autorizada e não afirma desfazer a ação.

**Tarefas técnicas:** Versionar permissões; invalidar sessões; registrar autor/razão; tratar fila pendente.

**Evidência de entrega:** Linha do tempo com revogação, ação retida e ação em reconciliação.

## Validação e Definition of Done

- Demonstrar sucesso e falha de cada story com dados de teste identificados.
- Conferir isolamento, permissões e ausência de exposição indevida nos contratos afetados.
- Verificar requisitos funcionais e vincular evidências às stories.
- Documentar configuração, limites, erros e dependências ainda não habilitadas.
- Não substituir pendência externa por dado fictício ou declaração de sucesso.
- Aceitar cada incremento somente após seus critérios; stories de releases futuras permanecem planejadas.
