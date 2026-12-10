# SPEC-15 — Studio de listings e revisão de publicação

**Status:** PLANEJADO — especificação proposta, sem implementação ou integração validada.
**Versão:** 1.0 — 8 de dezembro de 2026.
**Fonte conceitual:** seções 7.3, 7.5, 12.3, 13 e 23.
**Rota proposta:** `/produtos/:productId/listing`.
**Dependências de capacidade:** SPEC-01, SPEC-09, SPEC-14, SPEC-07, SPEC-08, SPEC-28, SPEC-29 e SPEC-30.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo e fronteira

**Componentes reutilizáveis:** SPEC-42, SPEC-43, SPEC-44 e SPEC-47. A comparação e os formulários não aprovam fatos nem publicam por conta própria.

Transformar ficha comprovada em pacote revisável de cadastro. Coordenar estrutura, conteúdo, ativos e pendências, mostrando o que está preparado, enviado e efetivamente confirmado.

**Inclui:** Editor por categoria, comparador, variações propostas, briefings de imagem/vídeo, conteúdo elegível de marca, checklist e publicação acompanhada.

**Não inclui:** Alegações não comprovadas, garantia de aceite ou duplicação de ASIN para contornar bloqueios.

## 2. Elementos da página

| Elemento | Conteúdo e regra |
|---|---|
| E-15-01 — Estrutura | Categoria, tipo, campos necessários e caminho novo produto/oferta existente. |
| E-15-02 — Editor | Atual, proposto, fato de origem, limite aplicável e validação por campo. |
| E-15-03 — Ativos e variações | Fotos, sequência, briefings, vídeo e estrutura proposta de variações. |
| E-15-04 — Revisão | Diferenças, alegações, campos sem controle do vendedor e pendências bloqueantes. |
| E-15-05 — Publicação | Versão, autorização, modo conectado/assistido e confirmação externa. |

## 3. Requisitos funcionais e permissões

- **RF-15-01:** Campos e limites dependem de esquema verificado para a categoria.
- **RF-15-02:** Mudança na ficha factual invalida revisão de conteúdo afetado.
- **RF-15-03:** Salvar rascunho não altera a Amazon.
- **RF-15-04:** A+ e personalização dependem de disponibilidade e elegibilidade verificadas.

Leitura exige acesso à conta e ao objeto; alterações exigem competência específica reaplicada no servidor. Links profundos não contornam restrições. A interface informa o motivo de uma ação indisponível sem expor informações de outra conta.

## 4. Dados, contratos e estados

ListingDraft, AttributeSchema, FieldDiff, AssetBrief, ValidationFinding e ExecutionReference; estados rascunho, em revisão, pronto, aprovado, enviado, confirmado e rejeitado.

**Contrato interno proposto:** ConsultarStudio(productId, contexto); GerarPacote(inputFactVersion); SalvarCampo(draftId, fieldId, value, expectedVersion); ValidarPacote(draftId); PrepararPublicacao(draftId). Executar é delegado à SPEC-08.

Estes contratos descrevem a aplicação Team Amazon, sem afirmar endpoints externos disponíveis. Consultas carregam contexto autorizado; comandos carregam correlação e versão esperada. Conflito não sobrescreve alterações silenciosamente.

## 5. Estados de interface e requisitos não funcionais

- Carregamento tem indicação textual; estado vazio explica ausência e próxima ação. Erro parcial preserva blocos válidos e permite recuperação localizada.
- Dados atrasados exibem atualização; acesso negado não revela o conteúdo. Falha de rede não gera sucesso fictício nem repetição cega de comando.
- Filtros e contexto acompanham a navegação. Listas extensas usam paginação; troca de contexto descarta respostas de consultas antigas.
- Teclado, foco visível, rótulos, erros ligados aos campos e informação independente de cores são obrigatórios. Em telas estreitas, manter conteúdo e ações críticos acessíveis.
- Metas quantitativas de desempenho serão medidas no piloto; diferenciar espera local e processamento externo.

## 6. Stories e sprints

Estimativas relativas e provisórias. Sprints indicam sequência, sem calendário ou capacidade contratada. Dependências do mesmo sprint exigem execução sequencial. A disponibilidade dos domínios acima precede a story que os utiliza.

### US-15-01 — Editar conteúdo com origem factual

**Sprint:** S17
**Etapa:** F09
**Prioridade:** P1
**Pontos:** 5
**Dependências:** Nenhuma story interna; observar dependências de capacidade.

Como responsável por conteúdo, quero editar listing a partir de fatos, para preparar cadastro consistente.

**Critérios de aceitação:**

1. Dada ficha validada, quando gero pacote, então atributos apontam para sua versão e evidências.
2. Dada certificação não comprovada, quando incluo alegação, então surge pendência bloqueante.

**Tarefas:** Criar editor por esquema, vínculo factual e validação de campos.

**Evidência de entrega:** Pacote com três atributos rastreáveis e alegação sem suporte bloqueada.

### US-15-02 — Preparar ativos e variações

**Sprint:** S17
**Etapa:** F09
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-15-01; observar dependências de capacidade.

Como operador, quero organizar imagens e variações, para representar corretamente o produto.

**Critérios de aceitação:**

1. Dadas fotos aprovadas, quando ordeno roteiro, então sequência e função de imagem são salvas.
2. Dada variação inválida, quando valido, então a combinação é identificada e impede publicação.

**Tarefas:** Gerenciar briefings e ativos; configurar relações e validar regra consultada.

**Evidência de entrega:** Roteiro visual e variações válida/inválida conferíveis.

### US-15-03 — Comparar e submeter versão

**Sprint:** S18
**Etapa:** F10
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-15-02; observar dependências de capacidade.

Como aprovador, quero comparar atual e proposto por campo, para aprovar mudança concreta.

**Critérios de aceitação:**

1. Dado pacote pronto, quando reviso, então vejo diferenças, objetos, pendências e plano de verificação.
2. Dada alteração material após aprovação, quando tento enviar, então autorização anterior não cobre a nova versão.

**Tarefas:** Implementar diff, checklist final e aprovação por versão.

**Evidência de entrega:** Comparação com autorização invalidada após mudança material.

### US-15-04 — Acompanhar publicação e confirmação

**Sprint:** S18
**Etapa:** F10
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-15-03; observar dependências de capacidade.

Como gestor, quero ver se conteúdo foi aplicado, para distinguir envio de publicação.

**Critérios de aceitação:**

1. Dada atualização aceita para processamento, quando acompanho, então enviada só muda após leitura confirmatória.
2. Dada aplicação parcial, quando verifico, então campos divergentes permanecem pendentes com evidência.

**Tarefas:** Integrar execução, comparar estado observado e registrar fallback assistido.

**Evidência de entrega:** Fluxo com aplicação parcial e confirmação independente dos campos aceitos.

## 7. Validação e Definition of Done

Demonstrar os cenários das quatro stories, autorização no servidor, troca de contexto, estados indisponíveis e navegação por teclado. Registrar resultados por story e divergências. Não executar mudanças externas de demonstração sem autorização.

Concluir somente com critérios aceitos, contratos documentados, falhas demonstradas e eventos auditáveis. Módulos futuros permanecem indisponíveis até suas dependências; dados simulados precisam de identificação.

**Premissas a validar:** fontes acessíveis, papéis humanos, volumes e cobertura das integrações. Mudanças nessas premissas reabrem as stories afetadas antes de ampliar o escopo.

