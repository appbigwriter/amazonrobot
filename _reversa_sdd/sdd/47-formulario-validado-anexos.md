# SPEC-47 — Elemento — Formulário validado e anexos

**Status:** 🟡 PLANEJADO — especificação para implementação futura.  
**Versão:** 1.0 · **Data:** 8 de dezembro de 2026.  
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 11, 13, 15, 20 e 23.  
**Dependências de capacidade:** SPEC-04 e SPEC-09.  
**Responsável de produto:** gestor da operação; responsável técnico a designar.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## Objetivo e resultado esperado

Fornecer edição reutilizável com validação compreensível, proveniência por campo e anexos seguros. Salvar rascunho não publica conteúdo nem confirma que uma informação declarada foi comprovada.

## Escopo e limites

Campos tipados, validação local/servidor, rascunho, anexos e conflito. Fora: regras específicas da categoria, autorização de publicação e revisão de listing completa.

Contratos internos propostos para implementação futura; nenhuma integração foi executada. Limites e parâmetros dependem de validação.

## Elementos e requisitos funcionais

| Elemento | Nome | Comportamento |
|---|---|---|
| E-47-01 | Campo e erro | Rótulo, ajuda, obrigatoriedade, unidade, valor, origem e erro associado; diferença entre ausente e inválido. |
| E-47-02 | Anexo e comprovação | Upload com progresso, tipo/tamanho, status de análise e referência de evidência; não renderizar conteúdo não liberado. |
| E-47-03 | Rascunho e conflito | Guardar revisão; recuperar formulário e comparar versão concorrente sem sobrescrever alteração alheia. |

- **RF-47-01:** Validação local melhora uso; servidor é autoridade final.
- **RF-47-02:** Campo factual mantém declarado/confirmado e referência de comprovação.
- **RF-47-03:** Anexo rejeitado não conta como prova disponível.
- **RF-47-04:** Rascunho e conteúdo aprovado/publicado possuem estados distintos.
- **RF-47-05:** Esquema dinâmico é dado validado, não código executável enviado pela fonte.

## Contratos, entidades e estados

Props: schema_ref, initial_values, evidence_refs, revision, context e capabilities. ValidateDraft retorna field_errors, warnings e blocking_reasons. SaveDraft recebe expected_revision, values e evidence_ids; retorna nova revisão ou conflito. AttachEvidence retorna referência da SPEC-04 e status. Eventos: field_changed, draft_saved, attachment_rejected e revision_conflict.

Comandos carregam contexto e revisão; o servidor revalida acesso e estado. Eventos identificam objeto, ator e correlação.

## Erros e requisitos não funcionais

FIELD_INVALID aponta campo e regra. UPLOAD_REJECTED mantém restante do rascunho. REVISION_CONFLICT exige comparação. ACCESS_REVOKED impede salvar; não atribui sucesso apenas porque o conteúdo está na memória do navegador.

Resumo de erros recebe foco e referencia campos. Progresso acessível, associação de rótulos, unidades e ajuda. Dados sensíveis não persistem em navegador sem política aprovada. Validar recuperação após falha sem duplicar anexo.

## Stories e alocação de sprint

Pontos são preliminares. Ordenar dependências dentro da sprint; consumo em página não cria dependência inversa do elemento.

### US-47-01 — Renderizar campos e validação acessível

**Sprint:** S04
**Etapa:** F02
**Prioridade:** P0  
**Pontos:** 3  
**Dependências:** Nenhuma.

Como operador, quero preencher campos com orientação para corrigir dados sem adivinhação.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado esquema válido, quando omitir campo obrigatório, então resumo aponta o campo e o foco permite corrigi-lo.
- **Dado/Quando/Então — falha ou limite:** Dada validação local burlada, quando salvar, então servidor rejeita o campo inválido.

**Tarefas técnicas:** Criar renderer tipado; associar rótulos/erros; mapear validação do servidor.

**Evidência de entrega:** Formulário com texto, número, unidade, seleção e erro navegável por teclado.

### US-47-02 — Anexar comprovação com progresso

**Sprint:** S04
**Etapa:** F02
**Prioridade:** P0  
**Pontos:** 3  
**Dependências:** US-47-01.

Como responsável por produto, quero vincular documento ao campo para registrar sua origem.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado arquivo permitido, quando anexar, então mostra progresso e referência de evidência após confirmação.
- **Dado/Quando/Então — falha ou limite:** Dado tipo inválido ou upload interrompido, quando falhar, então preserva rascunho sem marcar prova disponível.

**Tarefas técnicas:** Integrar upload da SPEC-04; deduplicar referência; tratar rejeição.

**Evidência de entrega:** Anexo aceito e interrompido sem perda dos campos preenchidos.

### US-47-03 — Salvar rascunho e resolver conflito

**Sprint:** S12
**Etapa:** F06
**Prioridade:** P0  
**Pontos:** 3  
**Dependências:** US-47-02.

Como operador, quero preservar edição sem sobrescrever trabalho concorrente.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado rascunho atualizado, quando salvar com revisão válida, então confirma revisão e origem dos campos.
- **Dado/Quando/Então — falha ou limite:** Dada revisão modificada por outra pessoa, quando salvar, então apresenta conflito sem sobrescrita automática.

**Tarefas técnicas:** Integrar expected_revision; criar aviso e recuperação; distinguir salvo/publicado.

**Evidência de entrega:** Duas sessões editando e rascunho recuperado após falha.

### US-47-04 — Aplicar esquema contextual de listing

**Sprint:** S17
**Etapa:** F09
**Prioridade:** P1  
**Pontos:** 3  
**Dependências:** US-47-03.

Como editor, quero campos aplicáveis ao produto para preparar cadastro sem inventar informação.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado esquema de categoria validado, quando carregar, então mostra requisitos e pendências com suas fontes.
- **Dado/Quando/Então — falha ou limite:** Dado esquema não confirmado ou atributo desconhecido, quando validar, então mantém pendência sem preencher automaticamente como fato.

**Tarefas técnicas:** Consumir esquema versionado; mostrar validade; preservar campos ao trocar requisito.

**Evidência de entrega:** Formulário de listing com atributo confirmado, ausente e regra pendente.

## Validação e Definition of Done

- Demonstrar sucesso e falha de cada story com dados de teste identificados.
- Conferir isolamento, permissões e ausência de exposição indevida nos contratos afetados.
- Verificar requisitos funcionais e vincular evidências às stories.
- Documentar configuração, limites, erros e dependências ainda não habilitadas.
- Não substituir pendência externa por dado fictício ou declaração de sucesso.
- Aceitar cada incremento somente após seus critérios; stories de releases futuras permanecem planejadas.
