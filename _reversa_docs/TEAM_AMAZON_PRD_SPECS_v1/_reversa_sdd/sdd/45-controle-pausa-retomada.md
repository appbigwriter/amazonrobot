# SPEC-45 — Elemento — Controle de pausa e retomada

**Status:** 🟡 PLANEJADO — especificação para implementação futura.  
**Versão:** 1.0 · **Data:** 8 de dezembro de 2026.  
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 22.3, 24, 31 e 34.5.  
**Dependências de capacidade:** SPEC-07, SPEC-08 e SPEC-09.  
**Responsável de produto:** gestor da operação; responsável técnico a designar.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## Objetivo e resultado esperado

Dar ao gestor uma visão fiel da pausa e de seu alcance. O componente solicita a barreira definida na SPEC-08; não implementa uma flag local nem promete cancelar ações já admitidas.

## Escopo e limites

Indicador, comando de pausa, resumo de ações em voo e retomada revisável. Fora: algoritmo de fencing, reconciliação externa e restauração de efeitos comerciais.

Contratos internos propostos para implementação futura; nenhuma integração foi executada. Limites e parâmetros dependem de validação.

## Elementos e requisitos funcionais

| Elemento | Nome | Comportamento |
|---|---|---|
| E-45-01 | Indicador de alcance | Mostra global/conta/agente conforme capacidade, estado confirmado, versão, autor e momento. |
| E-45-02 | Confirmação da pausa | Explica retenção de novos envios e continuidade da reconciliação; evita duplo envio. |
| E-45-03 | Retomada supervisionada | Exibe pendências, propostas desatualizadas e revalidação necessária, sem reenviar automaticamente tudo. |

- **RF-45-01:** Até confirmação do servidor, UI mostra solicitando e não pausado.
- **RF-45-02:** Ações admitidas antes da barreira são em voo; contadores não equivalem a cancelamento.
- **RF-45-03:** Retomada revalida versões, autorização e orçamento.
- **RF-45-04:** Nova geração ou revogação invalida comando baseado em snapshot antigo.

## Contratos, entidades e estados

Props: scope, pause_snapshot, in_flight_summary e capabilities. PauseSnapshot = {scope, state, generation, activated_at, actor, held_count, in_flight_count, unknown_count}. RequestPause(scope, expected_generation, reason, idempotency_key) e RequestResume(...) retornam snapshot confirmado ou conflito. Eventos: pause_requested, pause_confirmed, resume_confirmed, generation_conflict. O servidor coordena lease/barreira conforme SPEC-08.

Comandos carregam contexto e revisão; o servidor revalida acesso e estado. Eventos identificam objeto, ator e correlação.

## Erros e requisitos não funcionais

GENERATION_CONFLICT exige reler antes de confirmar. PERMISSION_REVOKED impede comando. STATUS_UNAVAILABLE mantém último estado com aviso, sem assumir pausa. TIMEOUT exige consulta por chave antes de repetir.

Controle acessível por teclado e nome explícito do escopo. Confirmação descreve efeito e devolve foco ao acionador. Estado crítico usa texto e ícone; atualizações de contadores não provocam anúncios excessivos. A UI não guarda segredo ou decide autorização.

## Stories e alocação de sprint

Pontos são preliminares. Ordenar dependências dentro da sprint; consumo em página não cria dependência inversa do elemento.

### US-45-01 — Exibir pausa e ações em voo

**Sprint:** S10
**Etapa:** F05
**Prioridade:** P0  
**Pontos:** 3  
**Dependências:** Nenhuma.

Como gestor, quero ver alcance e situação para saber quais mudanças estão retidas.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado snapshot confirmado, quando abrir, então mostra estado, geração e contadores de retidas/em voo/incertas.
- **Dado/Quando/Então — falha ou limite:** Dado snapshot atrasado, quando exibir, então marca atualização pendente sem assegurar pausa atual.

**Tarefas técnicas:** Criar indicador e resumo; consumir snapshot da SPEC-08.

**Evidência de entrega:** Estados ativo, pausado, solicitado e desconhecido com dados de teste.

### US-45-02 — Solicitar pausa idempotente

**Sprint:** S10
**Etapa:** F05
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-45-01.

Como gestor autorizado, quero pausar novos envios para revisar a operação.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado comando autorizado, quando servidor persistir barreira, então mostra confirmação e preserva acompanhamento de ações em voo.
- **Dado/Quando/Então — falha ou limite:** Dado timeout do comando, quando recuperar, então consulta mesma chave antes de repetir.

**Tarefas técnicas:** Integrar RequestPause; bloquear duplo clique; recuperar resultado incerto.

**Evidência de entrega:** Pausa confirmada e timeout sem duplicação ou afirmação prematura.

### US-45-03 — Retomar com revalidação explícita

**Sprint:** S12
**Etapa:** F06
**Prioridade:** P0  
**Pontos:** 3  
**Dependências:** US-45-02.

Como gestor, quero retomar entendendo pendências para evitar executar propostas antigas.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dada revisão de pendências, quando retomar, então confirma nova geração e informa quais tarefas exigem revalidação.
- **Dado/Quando/Então — falha ou limite:** Dada proposta desatualizada, quando retomar, então não a despacha automaticamente.

**Tarefas técnicas:** Criar resumo de retomada; integrar RequestResume; mostrar tarefas retidas.

**Evidência de entrega:** Retomada com proposta válida e proposta ainda bloqueada.

### US-45-04 — Tratar concorrência, acesso e teclado

**Sprint:** S12
**Etapa:** F06
**Prioridade:** P0  
**Pontos:** 3  
**Dependências:** US-45-02, US-45-03.

Como usuário, quero controle confiável mesmo com outra pessoa alterando o estado.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado uso por teclado, quando confirmar, então foco e anúncio comunicam estado confirmado.
- **Dado/Quando/Então — falha ou limite:** Dada geração alterada ou permissão revogada, quando enviar, então recusa e solicita releitura.

**Tarefas técnicas:** Testar conflito entre gestores; validar foco; exibir reason_code.

**Evidência de entrega:** Duas sessões concorrentes sem sobrescrita e cenário de acesso revogado.

## Validação e Definition of Done

- Demonstrar sucesso e falha de cada story com dados de teste identificados.
- Conferir isolamento, permissões e ausência de exposição indevida nos contratos afetados.
- Verificar requisitos funcionais e vincular evidências às stories.
- Documentar configuração, limites, erros e dependências ainda não habilitadas.
- Não substituir pendência externa por dado fictício ou declaração de sucesso.
- Aceitar cada incremento somente após seus critérios; stories de releases futuras permanecem planejadas.
