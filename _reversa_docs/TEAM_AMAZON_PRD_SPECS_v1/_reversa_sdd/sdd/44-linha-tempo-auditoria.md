# SPEC-44 — Elemento — Linha do tempo de auditoria

**Status:** 🟡 PLANEJADO — especificação para implementação futura.  
**Versão:** 1.0 · **Data:** 8 de dezembro de 2026.  
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 8.2, 19, 26.3 e 28.  
**Dependências de capacidade:** SPEC-06, SPEC-09 e SPEC-10.  
**Responsável de produto:** gestor da operação; responsável técnico a designar.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## Objetivo e resultado esperado

Permitir reconstruir uma decisão e suas mudanças sem confundir momento do fato com chegada do evento. O elemento é uma projeção de leitura auditável, reutilizável em casos, tarefas, produtos e execuções.

## Escopo e limites

Lista cronológica, filtros, paginação, detalhamento e referências. Fora: gravar eventos do domínio, alterar o histórico ou substituir a página de relatórios.

Contratos internos propostos para implementação futura; nenhuma integração foi executada. Limites e parâmetros dependem de validação.

## Elementos e requisitos funcionais

| Elemento | Nome | Comportamento |
|---|---|---|
| E-44-01 | Lista temporal | Agrupa eventos por dia com data, ator, ação, resultado e objeto; eventos simultâneos mantêm desempate estável. |
| E-44-02 | Detalhe de evento | Mostra motivo, correlação, revisão e referências autorizadas, com conteúdo sensível saneado. |
| E-44-03 | Navegação e atualização | Filtros por tipo/ator/resultado, cursor, link persistente e indicação de novos eventos sem deslocar o foco. |

- **RF-44-01:** Ordenar por momento do fato e desempatar por event_id; chegada tardia deve ser identificada.
- **RF-44-02:** Ausência de evento não comprova ausência de ação quando cobertura for parcial.
- **RF-44-03:** Acesso ao detalhe e à referência é revalidado no servidor.
- **RF-44-04:** Resultado desconhecido não usa badge de sucesso.

## Contratos, entidades e estados

Props: scope, object_ref, filters, cursor, timezone, capability e selected_event_id. QueryAuditTrail(scope, object_ref, filters, cursor) retorna items, next_cursor, completeness e refreshed_at. AuditItem usa AuditEvent da SPEC-10, incluindo occurred_at e received_at quando distintos. Eventos de UI: filter_changed, event_selected, reference_requested, refresh_requested. Não existe comando de edição/exclusão pelo elemento.

Comandos carregam contexto e revisão; o servidor revalida acesso e estado. Eventos identificam objeto, ator e correlação.

## Erros e requisitos não funcionais

CURSOR_EXPIRED permite recarregar preservando filtros. REFERENCE_FORBIDDEN omite conteúdo protegido. PARTIAL_HISTORY informa cobertura; evento sem referência acessível permanece identificável sem revelar segredo.

Lista semântica acessível, datas legíveis com fuso e navegação por teclado. Anunciar novos eventos sem roubar foco. Paginação preserva ordem; testes com grande histórico não podem exigir carregar tudo. Logs e detalhes não expõem payloads secretos.

## Stories e alocação de sprint

Pontos são preliminares. Ordenar dependências dentro da sprint; consumo em página não cria dependência inversa do elemento.

### US-44-01 — Renderizar eventos e ordenação estável

**Sprint:** S07
**Etapa:** F04
**Prioridade:** P0  
**Pontos:** 3  
**Dependências:** Nenhuma.

Como gestor, quero ler quem fez cada mudança para reconstruir uma decisão.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dados eventos simultâneos, quando renderizar, então ordena com desempate estável e mostra ator, resultado e fuso.
- **Dado/Quando/Então — falha ou limite:** Dado histórico parcial, quando abrir, então sinaliza cobertura incompleta sem afirmar que todas as ações estão presentes.

**Tarefas técnicas:** Mapear AuditItem; criar lista semântica e badges; tratar timestamps.

**Evidência de entrega:** Catálogo com eventos simultâneos, tardios, falha e desconhecido.

### US-44-02 — Filtrar e paginar sem perder contexto

**Sprint:** S07
**Etapa:** F04
**Prioridade:** P0  
**Pontos:** 3  
**Dependências:** US-44-01.

Como auditor, quero filtrar eventos para encontrar mudanças relevantes sem carregar todo o histórico.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado filtro por resultado, quando paginar, então mantém filtro e contexto sem repetir itens.
- **Dado/Quando/Então — falha ou limite:** Dado cursor vencido, quando buscar página, então oferece recarga e preserva seleção.

**Tarefas técnicas:** Integrar consulta paginada; armazenar filtros; deduplicar event_id.

**Evidência de entrega:** Consulta paginada consistente e recuperação de cursor inválido.

### US-44-03 — Abrir correlação e referências autorizadas

**Sprint:** S13
**Etapa:** F07
**Prioridade:** P0  
**Pontos:** 3  
**Dependências:** US-44-02.

Como operador, quero abrir a evidência da mudança para verificar sua justificativa.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado evento correlacionado, quando selecionar, então mostra revisão, motivo e referências permitidas.
- **Dado/Quando/Então — falha ou limite:** Dada referência sem acesso, quando abrir diretamente, então servidor nega sem expor conteúdo.

**Tarefas técnicas:** Criar painel de detalhe e links persistentes; tratar referências revogadas.

**Evidência de entrega:** Trilha caso-proposta-execução navegável e referência protegida.

### US-44-04 — Atualizar mantendo foco e leitura

**Sprint:** S13
**Etapa:** F07
**Prioridade:** P0  
**Pontos:** 2  
**Dependências:** US-44-03.

Como usuário de teclado, quero saber de novos eventos sem perder minha posição.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado novo evento, quando receber atualização, então anuncia disponibilidade e mantém foco até atualização solicitada.
- **Dado/Quando/Então — falha ou limite:** Dada falha de rede, quando atualizar, então preserva itens visíveis e informa defasagem.

**Tarefas técnicas:** Implementar região de anúncio; preservar foco/scroll; testar erros.

**Evidência de entrega:** Demonstração com teclado, evento novo e falha parcial.

## Validação e Definition of Done

- Demonstrar sucesso e falha de cada story com dados de teste identificados.
- Conferir isolamento, permissões e ausência de exposição indevida nos contratos afetados.
- Verificar requisitos funcionais e vincular evidências às stories.
- Documentar configuração, limites, erros e dependências ainda não habilitadas.
- Não substituir pendência externa por dado fictício ou declaração de sucesso.
- Aceitar cada incremento somente após seus critérios; stories de releases futuras permanecem planejadas.
