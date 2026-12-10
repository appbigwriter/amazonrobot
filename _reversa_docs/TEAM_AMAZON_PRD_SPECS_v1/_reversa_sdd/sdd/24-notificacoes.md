# SPEC-24 — Notificações e central de atenção

**Status:** PLANEJADO — especificação proposta, sem implementação ou integração validada.
**Versão:** 1.0 — 8 de dezembro de 2026.
**Fonte conceitual:** seções 18.3 e 26.4.
**Rota proposta:** `/notificacoes; /configuracoes/notificacoes`.
**Dependências de capacidade:** SPEC-01, SPEC-06, SPEC-09 e SPEC-10.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

Entregas por canal externo em F14 também dependem de SPEC-07 e SPEC-08: autorização do destinatário/conteúdo, despacho e reconciliação. A central interna em F07 não exige canal externo.

## 1. Objetivo e fronteira

**Componentes reutilizáveis:** SPEC-41, SPEC-44 e SPEC-47. Abrir o objeto de origem revalida acesso; ter recebido aviso não concede acesso persistente.

Avisar sobre mudanças que exigem atenção, com prioridade, contexto e controle de frequência. Evitar que uma sucessão de atualizações sem novidade esconda falhas e decisões importantes.

**Inclui:** Notificações internas, preferências, agrupamento, leitura, links para origem e canais adicionais configurados posteriormente.

**Não inclui:** Criar agendamentos ou enviar mensagens externas durante a elaboração destas specs; alertas sem acesso ao objeto.

## 2. Elementos da página

| Elemento | Conteúdo e regra |
|---|---|
| E-24-01 — Central | Evento, gravidade, objeto, data, estado lido e ação correspondente. |
| E-24-02 — Agrupamento | Reunir recorrências do mesmo problema sem apagar histórico nem eventos novos relevantes. |
| E-24-03 — Preferências | Tipo, canal, destinatário, horários e frequência conforme política. |
| E-24-04 — Entrega | Pendente, entregue, falhou, suprimida ou expirada; distinguir de leitura. |
| E-24-05 — Origem | Link ao caso, proposta, execução, integração ou resultado que motivou o aviso. |

## 3. Requisitos funcionais e permissões

- **RF-24-01:** Priorizar criticidade, decisão necessária, falha, conclusão e mudança material.
- **RF-24-02:** Silenciar canal não concede autorização nem encerra o caso.
- **RF-24-03:** Reavaliar acesso antes de entregar e abrir conteúdo.
- **RF-24-04:** Canais externos exigem configuração e autorização explícitas; conteúdo deve ser mínimo.

Leitura exige acesso à conta e ao objeto; alterações exigem competência específica reaplicada no servidor. Links profundos não contornam restrições. A interface informa o motivo de uma ação indisponível sem expor informações de outra conta.

## 4. Dados, contratos e estados

NotificationEvent, Notification, Subscription, DeliveryAttempt e Digest; leitura é separada do estado de entrega. Resultado externo desconhecido usa estado `unknown`, distinto de falha comprovada. Aceitação pelo provedor e leitura pelo destinatário também são estados diferentes.

**Contrato interno proposto:** ListarNotificacoes(contexto,filters,cursor); MarcarLida(id); SalvarPreferencia(input,expectedVersion); PrepararEntrega(eventId,recipient); ConsultarEntrega(id).

Estes contratos descrevem a aplicação Team Amazon, sem afirmar endpoints externos disponíveis. Consultas carregam contexto autorizado; comandos carregam correlação e versão esperada. Conflito não sobrescreve alterações silenciosamente.

## 5. Estados de interface e requisitos não funcionais

- Carregamento tem indicação textual; estado vazio explica ausência e próxima ação. Erro parcial preserva blocos válidos e permite recuperação localizada.
- Dados atrasados exibem atualização; acesso negado não revela o conteúdo. Falha de rede não gera sucesso fictício nem repetição cega de comando.
- Filtros e contexto acompanham a navegação. Listas extensas usam paginação; troca de contexto descarta respostas de consultas antigas.
- Teclado, foco visível, rótulos, erros ligados aos campos e informação independente de cores são obrigatórios. Em telas estreitas, manter conteúdo e ações críticos acessíveis.
- Metas quantitativas de desempenho serão medidas no piloto; diferenciar espera local e processamento externo.

## 6. Stories e sprints

Estimativas relativas e provisórias. Sprints indicam sequência, sem calendário ou capacidade contratada. Dependências do mesmo sprint exigem execução sequencial. A disponibilidade dos domínios acima precede a story que os utiliza.

### US-24-01 — Receber avisos internos relevantes

**Sprint:** S14
**Etapa:** F07
**Prioridade:** P0
**Pontos:** 3
**Dependências:** Nenhuma story interna; observar dependências de capacidade.

Como gestor, quero ver decisões e falhas relevantes, para agir no momento necessário.

**Critérios de aceitação:**

1. Dada aprovação pendente sob minha competência, quando evento ocorre, então recebo aviso com link correto.
2. Dado evento de conta inacessível, quando a distribuição roda, então não recebo seu conteúdo.

**Tarefas:** Criar central interna, classificação e filtro por destinatário.

**Evidência de entrega:** Aviso de aprovação e falha com destinatários corretos e isolamento.

### US-24-02 — Agrupar e reconhecer notificações

**Sprint:** S14
**Etapa:** F07
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-24-01; observar dependências de capacidade.

Como gestor, quero reduzir repetições sem perder novidades, para manter atenção útil.

**Critérios de aceitação:**

1. Dada repetição sem mudança do mesmo caso, quando chega novo evento, então aviso é agrupado.
2. Dada elevação de criticidade, quando agrupo, então a mudança relevante permanece destacada mesmo após leitura anterior.

**Tarefas:** Criar chave de agrupamento, leitura idempotente e atualização material.

**Evidência de entrega:** Sequência de repetição e escalonamento demonstrada sem ocultar gravidade.

### US-24-03 — Configurar preferências e canais

**Sprint:** S22
**Etapa:** F14
**Prioridade:** P1
**Pontos:** 3
**Dependências:** US-24-02; observar dependências de capacidade.

Como gestor, quero definir frequência e canais autorizados, para adequar os avisos à operação.

**Critérios de aceitação:**

1. Dada preferência válida, quando salvo, então eventos seguintes respeitam canal e janela definidos.
2. Dado canal externo não configurado, quando tento ativá-lo, então vejo requisito pendente sem envio de teste implícito.

**Tarefas:** Construir preferências, validação de destino e política de supressão.

**Evidência de entrega:** Preferência aplicada e canal não autorizado mantido inativo.

### US-24-04 — Acompanhar entrega e acesso

**Sprint:** S22
**Etapa:** F14
**Prioridade:** P1
**Pontos:** 3
**Dependências:** US-24-03; observar dependências de capacidade.

Como administrador, quero ver falhas de entrega, para corrigir comunicação sem duplicação.

**Critérios de aceitação:**

1. Dada falha transitória comprovadamente sem envio, quando reprocesso entrega permitida, então a tentativa se vincula ao evento original e à autorização válida.
2. Dado acesso revogado antes do envio, quando preparo entrega, então conteúdo protegido não é enviado.
3. Dado timeout de envio com resultado desconhecido, quando avalio retentativa, então consulto o estado e uso idempotência quando disponível; sem confirmação ou suporte, mantenho `unknown` e escalo, sem duplicar cegamente.

**Tarefas:** Implementar tentativas rastreáveis, deduplicação, autorização e verificação final de acesso; integrar executor/reconciliação e política de resultado desconhecido.

**Evidência de entrega:** Falha recuperada sem duplicação, timeout reconciliado e entrega bloqueada após revogação.

## 7. Validação e Definition of Done

Demonstrar os cenários das quatro stories, autorização no servidor, troca de contexto, estados indisponíveis e navegação por teclado. Registrar resultados por story e divergências. Não executar mudanças externas de demonstração sem autorização.

Concluir somente com critérios aceitos, contratos documentados, falhas demonstradas e eventos auditáveis. Módulos futuros permanecem indisponíveis até suas dependências; dados simulados precisam de identificação.

**Premissas a validar:** fontes acessíveis, papéis humanos, volumes e cobertura das integrações. Mudanças nessas premissas reabrem as stories afetadas antes de ampliar o escopo.

