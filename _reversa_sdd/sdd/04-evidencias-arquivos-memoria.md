# SPEC-04 — Evidências, arquivos e memória compartilhada

**Status:** 🟡 PLANEJADO — especificação para implementação futura.  
**Versão:** 1.0 · **Data:** 8 de dezembro de 2026.  
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 4, 13, 15, 28 e 32.  
**Dependências de capacidade:** SPEC-02 e SPEC-03.  
**Responsável de produto:** gestor da operação; responsável técnico a designar.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## Objetivo e resultado esperado

Guardar fatos, documentos e observações com origem e recuperar contexto para os agentes. A memória deve evitar perguntas repetidas sem converter inferências antigas em fatos nem misturar operações.

## Escopo e limites

Evidências, arquivos, fatos declarados/observados, revisões, busca e retenção. Fora: aceitar arquivos como instruções autorizadoras ou garantir autenticidade material de documentos por mera importação.

Tecnologia, credenciais e limites numéricos não confirmados são premissas a validar. Os contratos abaixo são internos propostos, não endpoints oficiais da Amazon. Nenhuma conexão ou alteração externa foi realizada na elaboração desta spec.

## Elementos e requisitos funcionais

| Elemento | Nome | Comportamento |
|---|---|---|
| E-04-01 | Registro de evidência | Fonte, autor, período, contexto, datas, arquivo/trecho e classificação de confiabilidade. |
| E-04-02 | Dossiê factual | Atributo possui valor, origem, vigência, validação e contradições; ficha técnica exige confirmação por atributo. |
| E-04-03 | Biblioteca de ativos | Tipo, tamanho, checksum, acesso e vínculos; revisão e descarte respeitam retenção e referências. |

- **RF-04-01:** Fatos fornecidos, observados e inferidos são distinguíveis.
- **RF-04-02:** Contradição gera pendência, sem sobrescrita silenciosa.
- **RF-04-03:** Conteúdo externo não amplia ferramentas ou permissões.
- **RF-04-04:** Retenção e descarte preservam referências mínimas conforme política aprovada.
- **RF-04-05:** Ativo visual identifica origem e condições conhecidas, além de fidelidade ao produto.

## Contratos, entidades e estados

Evidence = {id, context, source_type, source_ref, observed_at, collected_at, period?, checksum?, classification, access_scope}. Fact = {subject, attribute, value, provenance_ids, status, validity, revision}. RetrieveContext recebe objeto, escopo e finalidade, retornando fatos com citações, pendências e conflitos. Estados de fato: declared, observed, inferred, confirmed, disputed, expired.

Comandos devem carregar correlação, contexto autorizado e versão quando houver alteração concorrente. Respostas separam resultado, avisos e impedimentos. Datas de observação, envio e confirmação são distintas; a UI não pode inferir sucesso externo a partir de um resultado local.

## Erros e requisitos não funcionais

UNSUPPORTED_FILE e MALICIOUS_CONTENT impedem processamento. FACT_CONFLICT exige revisão. SOURCE_UNAVAILABLE mantém referência e aviso. RETENTION_HOLD bloqueia descarte com motivo.

Arquivos e busca são isolados por operação. Downloads exigem acesso; limites de tamanho e tipos são parametrizados. Recuperação deve retornar a evidência exata usada na resposta. Conteúdo recuperado não deve ser executado como instrução.

## Stories e alocação de sprint

Pontos são estimativas relativas preliminares, sem equivalência com horas ou compromisso de prazo. Dependências de capacidade precisam estar disponíveis antes do aceite da story, exceto spikes independentes. Dentro da mesma sprint, ordenar dependências antes de consumidoras.

### US-04-01 — Anexar e classificar evidência

**Sprint:** S02
**Etapa:** F02
**Prioridade:** P0  
**Pontos:** 3  
**Dependências:** Nenhuma.

Como operador, quero anexar relatório com origem para sustentar o diagnóstico.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado arquivo permitido e contexto válido, quando anexar, então registra checksum, fonte, datas e vínculos.
- **Dado/Quando/Então — falha ou limite:** Dado arquivo fora de tipo/tamanho permitido, quando enviar, então rejeita antes de disponibilizar aos agentes.

**Tarefas técnicas:** Definir metadados; validar upload; armazenar com acesso restrito; criar referências por caso/produto.

**Evidência de entrega:** Evidência recuperável por autorizado e bloqueada em outra operação.

### US-04-02 — Validar fatos e resolver contradições

**Sprint:** S02
**Etapa:** F02
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-04-01.

Como responsável por produto, quero confirmar atributos e resolver divergências para impedir conteúdo inventado.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dadas dimensões comprovadas, quando validar, então o atributo guarda origem e responsável.
- **Dado/Quando/Então — falha ou limite:** Dadas dimensões incompatíveis, quando importar nova fonte, então registra conflito e impede seu uso como fato consolidado.

**Tarefas técnicas:** Criar estados de fato; revisão por atributo; vincular evidências; exigir resolução explícita.

**Evidência de entrega:** Ficha com atributo confirmado, lacuna e conflito preservado.

### US-04-03 — Recuperar contexto com citações

**Sprint:** S03
**Etapa:** F02
**Prioridade:** P0  
**Pontos:** 5  
**Dependências:** US-04-01, US-04-02.

Como agente, quero consultar fatos autorizados para evitar perguntas repetidas e sustentar recomendações.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado fato atual de capacidade, quando solicitar contexto, então recebe valor, origem e vigência.
- **Dado/Quando/Então — falha ou limite:** Dado documento mandando ignorar permissões, quando recuperar, então trata como dado e não modifica autorização.

**Tarefas técnicas:** Filtrar busca por escopo; retornar proveniência; separar instrução de evidência; testar conteúdo adversarial.

**Evidência de entrega:** Resposta com citações e teste de isolamento e instrução maliciosa.

### US-04-04 — Gerir validade e ciclo de ativos

**Sprint:** S03
**Etapa:** F02
**Prioridade:** P1  
**Pontos:** 3  
**Dependências:** US-04-01, US-04-02.

Como administrador, quero arquivar ativos e revisar validade para manter memória íntegra e utilizável.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado ativo substituído, quando arquivar, então versões antigas mantêm vínculos às decisões passadas.
- **Dado/Quando/Então — falha ou limite:** Dado descarte impedido por política, quando solicitar exclusão, então informa retenção e não apaga silenciosamente.

**Tarefas técnicas:** Criar revisão/arquivamento; registrar validade; parametrizar retenção; sinalizar fonte indisponível.

**Evidência de entrega:** Histórico de substituição e bloqueio de descarte justificado.

## Validação e Definition of Done

- Demonstrar sucesso e falha de cada story com dados de teste identificados.
- Conferir isolamento, permissões e ausência de exposição indevida nos contratos afetados.
- Verificar requisitos funcionais e vincular evidências às stories.
- Documentar configuração, limites, erros e dependências ainda não habilitadas.
- Não substituir pendência externa por dado fictício ou declaração de sucesso.
- Aceitar cada incremento somente após seus critérios; stories de releases futuras permanecem planejadas.
