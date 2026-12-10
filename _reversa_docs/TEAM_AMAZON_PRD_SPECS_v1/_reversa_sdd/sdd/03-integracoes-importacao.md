# SPEC-03 — Integrações, capacidades e importação

**Status:** 🟡 PLANEJADO — especificação para implementação futura.  
**Versão:** 1.0 · **Data:** 8 de dezembro de 2026.  
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 11, 29 e 30.  
**Dependências de capacidade:** SPEC-01, SPEC-02 e SPEC-10 para implementação; spike F00 independente de capacidades implementadas.  
**Responsável de produto:** gestor da operação; responsável técnico a designar.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## Objetivo e resultado esperado

Estabelecer o que pode ser lido, alterado e verificado em cada fonte autorizada. A operação poderá funcionar por conexão, somente leitura, importação ou assistência, comunicando a cobertura efetiva sem pressupor acessos disponíveis.

## Escopo e limites

Matriz de capacidades, conexão autorizada, sincronização e importação validada. Fora: garantir acesso integral ao Seller Central, cadastrar aplicativos externos ou contratar serviços sem decisão do gestor.

Tecnologia, credenciais e limites numéricos não confirmados são premissas a validar. Os contratos abaixo são internos propostos, não endpoints oficiais da Amazon. Nenhuma conexão ou alteração externa foi realizada na elaboração desta spec.

## Elementos e requisitos funcionais

| Elemento | Nome | Comportamento |
|---|---|---|
| E-03-01 | Registro de capacidades | Por objeto e marketplace: leitura, escrita, verificação, autorização, granularidade, frequência, limites e alternativa assistida. |
| E-03-02 | Importador com prévia | Detecta formato conhecido; permite mapear campos e confirmar conta, período e moeda antes de incorporar. |
| E-03-03 | Sincronizador | Mantém cursor, tentativas e atualização; distingue falha, cobertura ausente, dados parciais e ausência real de registros. |

- **RF-03-01:** Credenciais são referências seguras e não valores expostos.
- **RF-03-02:** Importação exige contexto, período e proveniência.
- **RF-03-03:** Lote parcial não substitui silenciosamente período completo.
- **RF-03-04:** Reimportação é detectada; correção de lote exige versão e rastreabilidade.
- **RF-03-05:** Etapa assistida identifica ação humana e evidência de conclusão.

## Contratos, entidades e estados

ConnectorCapability = {provider, object_type, scope, read_mode, write_mode, verification_mode, constraints, validated_at, evidence_id}. FetchJob recebe context, capability_id e cursor; retorna registros normalizados, proveniência, next_cursor e completeness. ImportPreview retorna mapeamento, rejeições e períodos afetados. Endpoints externos e requisitos de aplicativo serão confirmados no spike, não definidos por este contrato interno.

Comandos devem carregar correlação, contexto autorizado e versão quando houver alteração concorrente. Respostas separam resultado, avisos e impedimentos. Datas de observação, envio e confirmação são distintas; a UI não pode inferir sucesso externo a partir de um resultado local.

## Erros e requisitos não funcionais

AUTH_REVOKED suspende coleta e orienta reconexão. RATE_LIMIT gera tentativa limitada. SCHEMA_UNKNOWN exige mapeamento. PARTIAL_IMPORT mostra rejeições sem declarar sucesso integral.

Validar tipo, tamanho, conteúdo e escopo antes da persistência. Atualizações devem ser idempotentes por identificador/proveniência. Quotas e frequência são condicionadas à fonte. Diferenciar datas de observação e coleta; registrar completude e atraso.

## Stories e alocação de sprint

Pontos são estimativas relativas preliminares, sem equivalência com horas ou compromisso de prazo. Dependências de capacidade precisam estar disponíveis antes do aceite da story, exceto spikes independentes. Dentro da mesma sprint, ordenar dependências antes de consumidoras.

### US-03-01 — Investigar viabilidade dos acessos críticos

**Sprint:** S00
**Etapa:** F00
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** Nenhuma.

Como gestor, quero uma matriz de acesso verificável para escolher o MVP sem depender de cobertura presumida.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dadas necessidades de catálogo, métricas e publicação, quando concluir spike, então cada capacidade registra fonte oficial, requisitos, modo e método de verificação.
- **Dado/Quando/Então — falha ou limite:** Dado acesso não concedido ou documentação insuficiente, quando registrar resultado, então marca não validado e propõe relatório ou assistência sem afirmar cobertura.

**Tarefas técnicas:** Inventariar fontes/permissões; pesquisar documentação oficial na execução futura; registrar evidências e decisão; estimar custos e riscos de acesso.

**Evidência de entrega:** Matriz de capacidades com data, evidências e lacunas; parecer de viabilidade, sem alegar conexão implementada.

### US-03-02 — Conectar fonte e registrar cobertura

**Sprint:** S02
**Etapa:** F02
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-03-01.

Como administrador, quero conectar fonte autorizada e ver sua cobertura para saber quais fluxos estão habilitados.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dada autorização válida, quando testar conexão, então registra escopo, modo e última conferência.
- **Dado/Quando/Então — falha ou limite:** Dada autorização revogada ou insuficiente, quando testar, então não mostra saúde normal nem habilita escrita.

**Tarefas técnicas:** Implementar adaptador validado; guardar referência do segredo; classificar falhas; emitir saúde e capacidades efetivas.

**Evidência de entrega:** Teste da fonte escolhida e consulta de cobertura sem exposição de token.

### US-03-03 — Importar relatório com prévia

**Sprint:** S02
**Etapa:** F02
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-03-01.

Como operador, quero revisar o mapeamento de relatório para incorporar dados no contexto correto.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado arquivo válido e contexto confirmado, quando importar, então cria lote rastreável e informa registros aceitos.
- **Dado/Quando/Então — falha ou limite:** Dado arquivo duplicado ou linhas inválidas, quando processar, então detecta duplicação ou apresenta rejeições sem contabilizar tudo como sucesso.

**Tarefas técnicas:** Criar prévia; normalizar campos; validar lote; registrar checksum e relatório de rejeições.

**Evidência de entrega:** Arquivo válido incorporado, inválido rejeitado e reimportação sem duplicação.

### US-03-04 — Retomar sincronização e preservar completude

**Sprint:** S02
**Etapa:** F02
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-03-02, US-03-03.

Como analista, quero conhecer atualização e completude para interpretar corretamente o dashboard.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dada coleta interrompida com cursor salvo, quando retomar, então continua sem repetir registros e preserva proveniência.
- **Dado/Quando/Então — falha ou limite:** Dado limite externo ou lote parcial, quando falhar, então mantém dados anteriores com aviso e tentativa limitada.

**Tarefas técnicas:** Persistir checkpoints; configurar backoff; registrar completude e datas; reconciliar lotes.

**Evidência de entrega:** Ensaio de interrupção/retomada com contagem consistente e aviso de dados parciais.

## Validação e Definition of Done

- Demonstrar sucesso e falha de cada story com dados de teste identificados.
- Conferir isolamento, permissões e ausência de exposição indevida nos contratos afetados.
- Verificar requisitos funcionais e vincular evidências às stories.
- Documentar configuração, limites, erros e dependências ainda não habilitadas.
- Não substituir pendência externa por dado fictício ou declaração de sucesso.
- Aceitar cada incremento somente após seus critérios; stories de releases futuras permanecem planejadas.
