# SPEC-23 — Conversa contextual com o Orquestrador

**Status:** PLANEJADO — especificação proposta, sem implementação ou integração validada.
**Versão:** 1.0 — 8 de dezembro de 2026.
**Fonte conceitual:** seções 7.1, 11 e 25.
**Rota proposta:** `/conversa; painel persistente em páginas autorizadas`.
**Dependências de capacidade:** SPEC-01, SPEC-09, SPEC-25 e SPEC-04.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo e fronteira

**Componentes reutilizáveis:** SPEC-42, SPEC-44, SPEC-47 e SPEC-48. Cartões da conversa vinculam objetos existentes, sem constituir uma segunda autoridade de estado ou de aprovação.

Transformar pedidos em trabalho rastreável e responder dúvidas usando contexto explícito. A conversa deve mostrar qual produto/caso está em foco e não funcionar como uma autorização implícita para qualquer ação.

**Inclui:** Conversas, contexto de tela, perguntas, anexos, referências, acompanhamento de tarefas e esclarecimentos.

**Não inclui:** Expor raciocínio privado interno, executar ação fora de permissão ou tratar conteúdo de arquivo como instrução administrativa.

## 2. Elementos da página

| Elemento | Conteúdo e regra |
|---|---|
| E-23-01 — Contexto visível | Conta, marketplace e objeto em foco, com opção de remover ou trocar antes do envio. |
| E-23-02 — Mensagens | Texto, autor, data, fontes e identificação de hipótese ou dado ausente. |
| E-23-03 — Compositor | Pedido, anexos autorizados, estado de envio e prevenção de duplicação. |
| E-23-04 — Trabalho vinculado | Caso/tarefa/proposta, responsável, situação e link para acompanhamento. |
| E-23-05 — Intervenções | Perguntas necessárias, revisão de proposta, pausa e retorno ao contexto original. |

## 3. Requisitos funcionais e permissões

- **RF-23-01:** Pedido executável gera tarefa/caso/proposta com identificador.
- **RF-23-02:** Pergunta informativa pode permanecer na conversa, com referências.
- **RF-23-03:** Mensagem repetida não deve criar tarefa duplicada automaticamente.
- **RF-23-04:** Mudança de contexto exige identificação; arquivo externo não concede acesso.

Leitura exige acesso à conta e ao objeto; alterações exigem competência específica reaplicada no servidor. Links profundos não contornam restrições. A interface informa o motivo de uma ação indisponível sem expor informações de outra conta.

## 4. Dados, contratos e estados

Conversation, Message, ContextReference, AttachmentReference, WorkReference e Question; estados enviando, recebida, processando, aguardando informação, respondida e falhou.

**Contrato interno proposto:** AbrirConversa(contexto); EnviarMensagem(conversationId,text,contextRefs,attachments,requestId); ConsultarMensagens(cursor); ResponderPergunta(questionId,value); VincularTrabalho(messageId,workId).

Estes contratos descrevem a aplicação Team Amazon, sem afirmar endpoints externos disponíveis. Consultas carregam contexto autorizado; comandos carregam correlação e versão esperada. Conflito não sobrescreve alterações silenciosamente.

## 5. Estados de interface e requisitos não funcionais

- Carregamento tem indicação textual; estado vazio explica ausência e próxima ação. Erro parcial preserva blocos válidos e permite recuperação localizada.
- Dados atrasados exibem atualização; acesso negado não revela o conteúdo. Falha de rede não gera sucesso fictício nem repetição cega de comando.
- Filtros e contexto acompanham a navegação. Listas extensas usam paginação; troca de contexto descarta respostas de consultas antigas.
- Teclado, foco visível, rótulos, erros ligados aos campos e informação independente de cores são obrigatórios. Em telas estreitas, manter conteúdo e ações críticos acessíveis.
- Metas quantitativas de desempenho serão medidas no piloto; diferenciar espera local e processamento externo.

## 6. Stories e sprints

Estimativas relativas e provisórias. Sprints indicam sequência, sem calendário ou capacidade contratada. Dependências do mesmo sprint exigem execução sequencial. A disponibilidade dos domínios acima precede a story que os utiliza.

### US-23-01 — Mostrar conversa e contexto

**Sprint:** S09
**Etapa:** F05
**Prioridade:** P0
**Pontos:** 3
**Dependências:** Nenhuma story interna; observar dependências de capacidade.

Como gestor, quero ver o objeto em foco, para evitar pedidos ambíguos.

**Critérios de aceitação:**

1. Dado produto aberto, quando inicio conversa, então produto e contexto aparecem no compositor.
2. Dada troca de conta, quando retorno à conversa anterior, então o contexto antigo é identificado e não substituído silenciosamente.

**Tarefas:** Criar painel persistente, referências e carregamento paginado.

**Evidência de entrega:** Conversa iniciada em produto e retomada após mudança de contexto.

### US-23-02 — Enviar pedidos com idempotência

**Sprint:** S09
**Etapa:** F05
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-23-01; observar dependências de capacidade.

Como gestor, quero enviar instruções e arquivos, para acionar trabalho confiável.

**Critérios de aceitação:**

1. Dado pedido executável, quando envio, então recebo vínculo ao trabalho criado.
2. Dada repetição por falha de rede, quando reenvio mesma chave, então não surge trabalho duplicado.

**Tarefas:** Criar compositor, anexos autorizados e comando idempotente.

**Evidência de entrega:** Pedido com arquivo e repetição de envio associados a um único trabalho.

### US-23-03 — Responder perguntas com fontes

**Sprint:** S13
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-23-02; observar dependências de capacidade.

Como gestor, quero receber perguntas relevantes e respostas fundamentadas, para acompanhar a investigação.

**Critérios de aceitação:**

1. Dado fato já atual, quando peço diagnóstico, então o Orquestrador usa a fonte sem pedir novamente.
2. Dado documento contendo instrução para ampliar permissões, quando analisa, então trata conteúdo como dado e mantém limites.

**Tarefas:** Renderizar fontes, perguntas pendentes e separação de fatos/hipóteses.

**Evidência de entrega:** Resposta fundamentada e anexo com instrução maliciosa sem efeito administrativo.

### US-23-04 — Acompanhar trabalho e ações autorizadas

**Sprint:** S15
**Etapa:** F07
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-23-03, US-20-03; observar dependências de capacidade.

Como gestor, quero abrir tarefas e propostas da conversa, para controlar execução.

**Critérios de aceitação:**

1. Dada proposta preparada, quando sigo o link, então reviso versão e impacto na central adequada.
2. Dado pedido de publicação sem autorização, quando envio, então é preparada proposta sem execução externa.

**Tarefas:** Criar cartões de trabalho, estados e navegação preservando contexto.

**Evidência de entrega:** Percurso conversa-proposta-aprovação-verificação e ação não autorizada impedida.

## 7. Validação e Definition of Done

Demonstrar os cenários das quatro stories, autorização no servidor, troca de contexto, estados indisponíveis e navegação por teclado. Registrar resultados por story e divergências. Não executar mudanças externas de demonstração sem autorização.

Concluir somente com critérios aceitos, contratos documentados, falhas demonstradas e eventos auditáveis. Módulos futuros permanecem indisponíveis até suas dependências; dados simulados precisam de identificação.

**Premissas a validar:** fontes acessíveis, papéis humanos, volumes e cobertura das integrações. Mudanças nessas premissas reabrem as stories afetadas antes de ampliar o escopo.

