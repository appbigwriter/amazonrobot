# SPEC-17 — Personalização e avaliação de programas

**Status:** PLANEJADO — especificação proposta, sem implementação ou integração validada.
**Versão:** 1.0 — 8 de dezembro de 2026.
**Fonte conceitual:** seções 7.6, 12.5, 14 e 34.3.
**Rota proposta:** `/programas; /produtos/:productId/personalizacao`.
**Dependências de capacidade:** SPEC-01, SPEC-09, SPEC-31, SPEC-38; SPEC-07/08 para implantação.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo e fronteira

**Componentes reutilizáveis:** SPEC-42, SPEC-43 e SPEC-47. Preservar as dimensões independentes de disponibilidade regional, elegibilidade da conta e adequação do produto definidas em SPEC-31.

Avaliar Custom e demais programas pela necessidade do produto, condições locais e viabilidade. Separar avaliação, recomendação, decisão e implantação verificada.

**Inclui:** Matriz de programas, parecer, modelo de personalização, requisitos, custos e teste do fluxo.

**Não inclui:** Presumir Custom disponível no país, substituir variação sem análise ou aderir automaticamente.

## 2. Elementos da página

| Elemento | Conteúdo e regra |
|---|---|
| E-17-01 — Programas | Necessidade, disponibilidade observada, elegibilidade, custo e próxima verificação. |
| E-17-02 — Parecer | Benefícios esperados, restrições, fonte local e alternativas. |
| E-17-03 — Modelo | Opções conforme capacidade validada, texto, arquivo, limites e instruções. |
| E-17-04 — Produção | Prazo, custo adicional, capacidade e transmissão de especificações. |
| E-17-05 — Teste | Entradas, resultado esperado, evidência e estado da implantação. |

## 3. Requisitos funcionais e permissões

- **RF-17-01:** Regra de outro marketplace não é transferida automaticamente.
- **RF-17-02:** Custom não é recurso genérico de SEO.
- **RF-17-03:** Parecer pode recomendar não aderir e explicar motivos.
- **RF-17-04:** Recomendação não autoriza adesão; condições e custos são revisáveis.

Leitura exige acesso à conta e ao objeto; alterações exigem competência específica reaplicada no servidor. Links profundos não contornam restrições. A interface informa o motivo de uma ação indisponível sem expor informações de outra conta.

## 4. Dados, contratos e estados

ProgramAssessment, EligibilityEvidence, CustomizationModel, ProductionRequirement e EnrollmentProposal; estados não avaliado, em análise, elegível observado, indisponível, recomendado, aprovado e implantado verificado.

**Contrato interno proposto:** ConsultarProgramas(contexto); SolicitarAvaliacao(programId, productIds); SalvarModeloPersonalizacao(id, options, expectedVersion); PrepararImplantacao(assessmentId). Elegibilidade inclui source e checkedAt.

Estes contratos descrevem a aplicação Team Amazon, sem afirmar endpoints externos disponíveis. Consultas carregam contexto autorizado; comandos carregam correlação e versão esperada. Conflito não sobrescreve alterações silenciosamente.

## 5. Estados de interface e requisitos não funcionais

- Carregamento tem indicação textual; estado vazio explica ausência e próxima ação. Erro parcial preserva blocos válidos e permite recuperação localizada.
- Dados atrasados exibem atualização; acesso negado não revela o conteúdo. Falha de rede não gera sucesso fictício nem repetição cega de comando.
- Filtros e contexto acompanham a navegação. Listas extensas usam paginação; troca de contexto descarta respostas de consultas antigas.
- Teclado, foco visível, rótulos, erros ligados aos campos e informação independente de cores são obrigatórios. Em telas estreitas, manter conteúdo e ações críticos acessíveis.
- Metas quantitativas de desempenho serão medidas no piloto; diferenciar espera local e processamento externo.

## 6. Stories e sprints

Estimativas relativas e provisórias. Sprints indicam sequência, sem calendário ou capacidade contratada. Dependências do mesmo sprint exigem execução sequencial. A disponibilidade dos domínios acima precede a story que os utiliza.

### US-17-01 — Avaliar necessidade e condições locais

**Sprint:** S19
**Etapa:** F11
**Prioridade:** P1
**Pontos:** 3
**Dependências:** Nenhuma story interna; observar dependências de capacidade.

Como gestor, quero avaliar programas por necessidade, para escolher recursos pertinentes.

**Critérios de aceitação:**

1. Dado produto e marketplace, quando solicito avaliação, então parecer identifica necessidade, fonte e data.
2. Dada disponibilidade não verificada, quando consulto Custom, então vejo pendência sem promessa de implantação.

**Tarefas:** Criar matriz, seleção de produtos e rastreio de regras locais.

**Evidência de entrega:** Parecer confirmado e caso sem confirmação distinguidos.

### US-17-02 — Configurar modelo de personalização

**Sprint:** S19
**Etapa:** F11
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-17-01; observar dependências de capacidade.

Como responsável por produto, quero definir entradas do comprador, para receber especificações produzíveis.

**Critérios de aceitação:**

1. Dado limite de texto validado, quando monto opção, então prévia mostra instrução e saída esperada.
2. Dada opção incompatível com material, quando valido, então combinação é recusada com motivo.

**Tarefas:** Criar editor de opções, validação de combinação e prévia produtiva.

**Evidência de entrega:** Modelo com texto/arquivo e combinação inválida demonstrados.

### US-17-03 — Validar operação e economia

**Sprint:** S19
**Etapa:** F11
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-17-02; observar dependências de capacidade.

Como gestor, quero conferir capacidade e custos, para evitar oferta inviável.

**Critérios de aceitação:**

1. Dado modelo com custo e prazo, quando reviso, então margem e capacidade mostram suas hipóteses.
2. Dada capacidade desconhecida, quando peço implantação, então dependência bloqueante vai à Logística.

**Tarefas:** Integrar pareceres financeiros/logísticos e registrar decisão comercial.

**Evidência de entrega:** Avaliação ligada a custo, capacidade e decisão de aderir ou não.

### US-17-04 — Testar e verificar implantação

**Sprint:** S19
**Etapa:** F11
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-17-03; observar dependências de capacidade.

Como operador, quero validar fluxo de personalização, para assegurar especificação correta.

**Critérios de aceitação:**

1. Dado teste autorizado, quando simulo entrada válida, então a especificação é conferida no destino produtivo.
2. Dado fluxo que perde arquivo, quando verifico, então implantação não é concluída.

**Tarefas:** Criar roteiro, proposta e acompanhamento conectado/assistido.

**Evidência de entrega:** Teste completo, falha de transmissão e confirmação após correção registrados.

## 7. Validação e Definition of Done

Demonstrar os cenários das quatro stories, autorização no servidor, troca de contexto, estados indisponíveis e navegação por teclado. Registrar resultados por story e divergências. Não executar mudanças externas de demonstração sem autorização.

Concluir somente com critérios aceitos, contratos documentados, falhas demonstradas e eventos auditáveis. Módulos futuros permanecem indisponíveis até suas dependências; dados simulados precisam de identificação.

**Premissas a validar:** fontes acessíveis, papéis humanos, volumes e cobertura das integrações. Mudanças nessas premissas reabrem as stories afetadas antes de ampliar o escopo.

