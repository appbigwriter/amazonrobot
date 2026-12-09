# SPEC-43 — Elemento comparador de versões e decisão

**Status:** PLANEJADO — contrato proposto, sem componente implementado.
**Versão:** 1.0 — 8 de dezembro de 2026.
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 23, 24, 28.2 e 31; [PRD](../prd.md), seções 8, 11, 12 e 15.
**Dependências de capacidade:** SPEC-09; SPEC-07 para decisão real. F04 define contrato/diff com fixture; F06 integra propostas; F07 integra decisões..

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo, fronteira e reutilização

Apresentar mudanças específicas com revisões imutáveis e permitir solicitar uma decisão informada. O elemento não aprova localmente, não executa e não chama um resultado enviado de confirmado.

**Inclui:** Comparação de campos, alcance, custos, evidências, pendências e emissão de intenção de aprovar, rejeitar ou pedir ajustes.
**Não inclui:** Determinar mérito comercial, conceder autorização, publicar ou calcular impacto econômico não fornecido.

SPEC-09 mantém registro, tokens visuais e convenções do design system. Esta spec define o comportamento especializado do elemento. Páginas consumidoras adaptam seus dados e eventos sem duplicar a lógica fundamental. O servidor continua responsável por acesso e decisões.

## 2. Partes relevantes e requisitos

| Elemento | Responsabilidade |
|---|---|
| E-43-01 — Diff | Campo, antes/depois, tipo da mudança e fonte; omissão, remoção e valor vazio são distintos. |
| E-43-02 — Contexto da proposta | Objeto, conta, versão, hash, custo, validade e plano de verificação. |
| E-43-03 — Decisão | Ações permitidas, motivo, pendência e resposta confirmada do servidor. |

- **RF-43-01:** Cada intenção carrega proposalId, revision e payloadHash revisados.
- **RF-43-02:** Mudança na proposta durante revisão marca comparação vencida e invalida confirmação local.
- **RF-43-03:** Aceitar evento não significa decisão persistida; sucesso exige retorno do domínio.
- **RF-43-04:** Capacidade visual é informativa; servidor revalida competência, versão e política.

## 3. Contrato interno de composição

VersionDecisionProps = {proposalId,revision,payloadHash,contextId,baseRevision,fields:[{path,before,after,changeKind,sourceRefs}],scope,costs,blockers,verificationPlan,expiresAt?,capabilities,decisionState,loading,error?}. ChangeKind distingue added,changed,removed,unchanged.

Eventos: decisionRequested({proposalId,revision,payloadHash,decision,reason,requestId}); evidenceRequested({ref}); reloadRequested({proposalId}); dismissed. Não emitir executeRequested; publicação pertence à camada executora.

Props são imutáveis; eventos expressam intenção. Confirmação vem do consumidor, sem conceder autorização ou capacidade externa.

## 4. Estados, erros e acessibilidade

Carregando, pronto, sem diferenças, parcial, com bloqueio, vencido, decisão pendente, decisão confirmada e falha. Timeout de decisão mantém resultado desconhecido até reconciliação; duplo clique não gera nova intenção independente.

Diff oferece rótulos antes/depois e sinalização textual de adição/remoção. Ordem de leitura preserva cada campo. Ações e motivo são acessíveis por teclado; diálogo gerencia foco, mas Escape não cancela decisão já enviada ao servidor.

Falha não deve anunciar sucesso. Testar desktop e viewport estreito, sem esconder contexto ou ação essencial. Valores e rótulos devem ser localizáveis. Conteúdo não pode depender apenas de cor.

## 5. Stories e sprints

Pontos relativos e provisórios; sprints indicam ordem, sem datas. Dependências de capacidade precedem integração real. Um exemplo isolado usa dados de demonstração explicitamente identificados e não satisfaz aceite de uma conexão externa.

### US-43-01 — Comparar mudanças tipadas

**Sprint:** S07
**Etapa:** F04
**Prioridade:** P0
**Pontos:** 3
**Dependências:** Nenhuma story interna; observar capacidades declaradas.

Como aprovador, quero distinguir tipos de alteração, para revisar precisamente.

**Critérios de aceitação:**

1. Dado campo removido e outro vazio, quando renderizo fixture, então remoção e valor vazio aparecem distintos.
2. Dado schema de diff inválido, quando recebo dados, então erro de contrato impede decisão.

**Tarefas:** Definir changeKind, comparação estruturada e fixtures tipadas.

**Evidência de entrega:** Comparação isolada com adição, remoção, mudança e vazio.

### US-43-02 — Integrar proposta e fundamentos

**Sprint:** S11
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-43-01; observar capacidades declaradas.

Como aprovador, quero ver alcance, custo e fonte, para avaliar mudança concreta.

**Critérios de aceitação:**

1. Dada proposta atual, quando abro, então versão, hash, evidências e verificações acompanham o diff.
2. Dada proposta atualizada durante revisão, quando recebo nova revisão, então a comparação antiga fica vencida.

**Tarefas:** Criar adaptador de proposta, metadados e detecção de revisão concorrente.

**Evidência de entrega:** Proposta integrada e atualização concorrente sem aprovação da versão errada.

### US-43-03 — Solicitar decisão versionada

**Sprint:** S13
**Etapa:** F07
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-43-02; observar capacidades declaradas.

Como aprovador, quero decidir sobre a versão revisada, para controlar mudanças autorizadas.

**Critérios de aceitação:**

1. Dada competência informada e proposta válida, quando aprovo, então evento contém versão/hash e aguarda confirmação.
2. Dado acesso negado pelo domínio, quando retorna erro, então nenhuma aprovação local é apresentada.

**Tarefas:** Integrar SPEC-07, idempotência, motivo e retorno confirmado.

**Evidência de entrega:** Aprovação, rejeição e ajustes com payloads rastreados ao domínio.

### US-43-04 — Recuperar incerteza e validar teclado

**Sprint:** S13
**Etapa:** F07
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-43-03; observar capacidades declaradas.

Como gestor, quero entender decisão incerta, para evitar repetir autorização indevidamente.

**Critérios de aceitação:**

1. Dado timeout após envio, quando consulto, então a UI mantém pendência e solicita reconciliação.
2. Dado duplo clique ou Enter repetido, quando decisão está pendente, então não surge nova intenção independente.

**Tarefas:** Implementar trava por requestId, estado desconhecido e testes de foco.

**Evidência de entrega:** Timeout sem aprovação fictícia e navegação acessível com prevenção de duplicação.

## 6. Validação e Definition of Done

Demonstrar as quatro stories sem efeitos externos, com teclado, foco, atualização assíncrona e isolamento. Registrar estados, eventos e resultados.

Aceite exige contrato documentado, comportamento determinístico para as mesmas props e estados de falha reproduzíveis. A integração com uma página é evidência adicional, sem transferir para este elemento a responsabilidade pelo fluxo de negócio completo.

**Premissas:** biblioteca de UI, tokens, volumes e atualização a validar.

