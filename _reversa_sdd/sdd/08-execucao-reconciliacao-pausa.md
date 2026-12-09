# SPEC-08 — Execução externa, reconciliação e pausa global

**Status:** 🟡 PLANEJADO — especificação para implementação futura.  
**Versão:** 1.0 · **Data:** 8 de dezembro de 2026.  
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 12, 22.3, 23, 24 e 31.  
**Dependências de capacidade:** SPEC-03, SPEC-06, SPEC-07 e SPEC-10.  
**Responsável de produto:** gestor da operação; responsável técnico a designar.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## Objetivo e resultado esperado

Executar ações autorizadas sem confundir envio com aplicação. Controlar repetição, concorrência, estados desconhecidos e pausa global, mantendo a verificação das ações já iniciadas.

## Escopo e limites

Fila de ações, despacho, estado, reconciliação, compensação e pausa. Fora: garantir reversão de efeitos consumados ou presumir cancelamento externo suportado por todas as fontes.

O despachante de F04 é exercitado com adaptador de teste. Escrita externa real só pode ser habilitada após aceite de reconciliação, pausa e verificação em F05, além das autorizações e condições operacionais do piloto. Não liberar o despacho isoladamente por a primeira story estar concluída.

Tecnologia, credenciais e limites numéricos não confirmados são premissas a validar. Os contratos abaixo são internos propostos, não endpoints oficiais da Amazon. Nenhuma conexão ou alteração externa foi realizada na elaboração desta spec.

## Elementos e requisitos funcionais

| Elemento | Nome | Comportamento |
|---|---|---|
| E-08-01 | Despachante | Valida contexto, revisão, política, orçamento, atualidade e exclusividade antes da chamada externa. |
| E-08-02 | Reconciliador | Consulta estado efetivo e identifica aplicação total, parcial, rejeição ou divergência. |
| E-08-03 | Pausa e compensação | Pausa novos envios; mantém reconciliação; compensação é nova proposta autorizada com limitações explícitas. |

- **RF-08-01:** Resultado desconhecido exige consulta antes de repetir ação potencialmente não idempotente.
- **RF-08-02:** Chave lógica não pode gerar despachos cegos múltiplos.
- **RF-08-03:** Alterações conflitantes por objeto são serializadas e revisão é conferida quando disponível.
- **RF-08-04:** Timeout não equivale a falha sem efeito.
- **RF-08-05:** Pausa retém novos envios e acompanha ações em voo.
- **RF-08-06:** Restaurar configuração não recupera gasto, mensagem enviada ou efeito comercial consumado.

## Contratos, entidades e estados

Execution = {id, proposal_revision, target, idempotency_key, expected_external_revision?, state, attempts, submitted_at?, response_ref?, verified_at?}. Estados: queued, held, sending, submitted, unknown, applied, partially_applied, rejected, failed, verified e cancelled_before_send. PausePolicy é conferida no despacho. ReconcileExecution retorna snapshot e diferenças, incluindo método e data.

**Barreira de despacho:** a concessão de um lease/token de envio e a ativação de pausa devem usar a mesma coordenação transacional ou mecanismo equivalente de fencing por geração. Uma ação admitida antes da pausa é classificada como em voo, mesmo se a chamada de rede ainda não terminou. Ações sem lease válido obtido antes da barreira não são enviadas. Conferir uma flag e depois enviar, sem coordenação, não satisfaz o requisito. Tokens vencidos ou de geração revogada não autorizam novo despacho.

Comandos devem carregar correlação, contexto autorizado e versão quando houver alteração concorrente. Respostas separam resultado, avisos e impedimentos. Datas de observação, envio e confirmação são distintas; a UI não pode inferir sucesso externo a partir de um resultado local.

## Erros e requisitos não funcionais

EXTERNAL_TIMEOUT gera unknown. EXTERNAL_REJECTION preserva razão saneada. STALE_TARGET retém para revisão. PARTIAL_APPLY registra diferenças. VERIFICATION_UNAVAILABLE exige assistência documentada.

Fila pode entregar mensagem repetidamente; efeito exatamente uma vez não é presumido sem suporte externo. Logs correlacionam proposta e chamadas. Retentativas têm limite/backoff por classe de erro; ausência de idempotência exige política específica.

## Stories e alocação de sprint

Pontos são estimativas relativas preliminares, sem equivalência com horas ou compromisso de prazo. Dependências de capacidade precisam estar disponíveis antes do aceite da story, exceto spikes independentes. Dentro da mesma sprint, ordenar dependências antes de consumidoras.

### US-08-01 — Despachar com pré-condições

**Sprint:** S07
**Etapa:** F04
**Prioridade:** P0  
**Pontos:** 8  
**Dependências:** Nenhuma.

Como gestor, quero enviar somente alterações ainda válidas para evitar execução fora do combinado.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dada proposta autorizada e objeto sem conflito, quando despachar, então registra chave, autorização e snapshot enviado.
- **Dado/Quando/Então — falha ou limite:** Dado objeto alterado ou edição conflitante em curso, quando despachar, então retém sem sobrescrever.

**Tarefas técnicas:** Criar fila; conferir política/revisão; bloquear por objeto; registrar payload saneado e correlação.

**Evidência de entrega:** Envio válido e conflito retido antes da chamada externa.

### US-08-02 — Reconciliar timeout e aplicação parcial

**Sprint:** S08
**Etapa:** F05
**Prioridade:** P0  
**Pontos:** 8  
**Dependências:** US-08-01.

Como operador, quero conhecer o resultado efetivo para não repetir ação já aplicada.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado timeout após envio, quando consultar fonte e encontrar alteração aplicada, então atualiza sem reenviar.
- **Dado/Quando/Então — falha ou limite:** Dada aplicação parcial ou verificação indisponível, quando reconciliar, então registra divergência e passo específico sem sucesso integral.

**Tarefas técnicas:** Implementar adaptador de verificação; classificar respostas; limitar retries; criar rota assistida.

**Evidência de entrega:** Timeout, rejeição e parcial com linha do tempo e ausência de envio duplicado.

### US-08-03 — Pausar e acompanhar ações em voo

**Sprint:** S08
**Etapa:** F05
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-08-01, US-08-02.

Como gestor, quero pausar alterações para revisar a operação sem perder acompanhamento do já enviado.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dada pausa confirmada, quando tarefa chegar ao despacho, então fica retida e ações enviadas continuam reconciliadas.
- **Dado/Quando/Então — falha ou limite:** Dada proposta desatualizada, quando retomar, então não executa até revalidação.
- **Dado/Quando/Então — corrida:** Dados dois trabalhadores competindo com a ativação de pausa, quando a barreira for persistida, então somente ações admitidas anteriormente podem constar como em voo; nenhuma concessão posterior autoriza envio e o histórico identifica a ordem.

**Tarefas técnicas:** Criar pausa global/por escopo; implementar barreira/lease com fencing; classificar em voo; testar concorrência com pausa/revogação; registrar retomada.

**Evidência de entrega:** Fila retida, ação em voo e retomada sem bypass.

### US-08-04 — Preparar compensação e fechar verificação

**Sprint:** S08
**Etapa:** F05
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-08-02, US-08-03.

Como aprovador, quero avaliar restauração possível para corrigir mudança sem supor reversão total.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado preço anterior conhecido, quando preparar compensação, então mostra novo antes/depois e exige autorização aplicável.
- **Dado/Quando/Então — falha ou limite:** Dado gasto já consumado, quando pedir desfazer, então informa irreversibilidade e apresenta ações futuras cabíveis.

**Tarefas técnicas:** Guardar snapshot; gerar proposta compensatória; vincular verificação ao critério do caso.

**Evidência de entrega:** Compensação revisável e caso concluído somente com estado conferido.

## Validação e Definition of Done

- Demonstrar sucesso e falha de cada story com dados de teste identificados.
- Conferir isolamento, permissões e ausência de exposição indevida nos contratos afetados.
- Verificar requisitos funcionais e vincular evidências às stories.
- Documentar configuração, limites, erros e dependências ainda não habilitadas.
- Não substituir pendência externa por dado fictício ou declaração de sucesso.
- Aceitar cada incremento somente após seus critérios; stories de releases futuras permanecem planejadas.
