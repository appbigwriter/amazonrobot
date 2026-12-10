# SPEC-22 — Configurações, integrações e administração

**Status:** PLANEJADO — especificação proposta, sem implementação ou integração validada.
**Versão:** 1.0 — 8 de dezembro de 2026.
**Fonte conceitual:** seções 6, 24, 30, 32 e 33.
**Rota proposta:** `/configuracoes; /configuracoes/integracoes`.
**Dependências de capacidade:** SPEC-01, SPEC-03, SPEC-07, SPEC-09 e SPEC-10.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo e fronteira

**Componentes reutilizáveis:** SPEC-39, SPEC-43, SPEC-45 e SPEC-47, consumidos por incremento. A configuração básica F02 não exige a decisão/pausa completas de sprints posteriores; controles avançados ficam indisponíveis até sua integração.

Centralizar quem pode acessar a operação, quais fontes estão disponíveis e quais limites controlam agentes e gastos. Tornar explícita a diferença entre conexão ativa e capacidade funcional validada.

**Inclui:** Contas, usuários, papéis, conexões, importações, regras, orçamentos, atualização e configuração de múltiplos contextos.

**Não inclui:** Expor tokens, ampliar acesso externo sem consentimento ou escolher definitivamente infraestrutura neste documento.

## 2. Elementos da página

| Elemento | Conteúdo e regra |
|---|---|
| E-22-01 — Usuários | Convite, papel, escopo, situação e revogação conforme política. |
| E-22-02 — Conexões | Fonte, conta, permissões, modo, última sincronização e capacidades. |
| E-22-03 — Importações | Arquivo, mapeamento, prévia, erros por linha e histórico de processamento. |
| E-22-04 — Políticas | Regras por agente/ação, teto, validade, moeda e orçamento de IA separado. |
| E-22-05 — Contextos | Contas/marketplaces habilitados, moeda, fuso e isolamento. |

## 3. Requisitos funcionais e permissões

- **RF-22-01:** Credenciais não aparecem em formulários de texto livre nem logs.
- **RF-22-02:** Revogar integração impede novas ações e inicia tratamento das pendências.
- **RF-22-03:** Regra permissiva exige papel adequado e mantém histórico.
- **RF-22-04:** Múltiplas contas não concedem leitura cruzada por padrão.

Leitura exige acesso à conta e ao objeto; alterações exigem competência específica reaplicada no servidor. Links profundos não contornam restrições. A interface informa o motivo de uma ação indisponível sem expor informações de outra conta.

## 4. Dados, contratos e estados

UserRole, Connection, CapabilityMatrix, ImportJob, PolicyVersion, Budget e AccountContext; conexão pendente, ativa, leitura limitada, vencida ou revogada.

**Contrato interno proposto:** ListarConexoes(contexto); IniciarAutorizacao(provider,scope); RevogarConexao(id); PrepararImportacao(fileId,mapping); SalvarPolitica(policy,expectedVersion); ConfigurarContexto(accountId,marketplace).

Estes contratos descrevem a aplicação Team Amazon, sem afirmar endpoints externos disponíveis. Consultas carregam contexto autorizado; comandos carregam correlação e versão esperada. Conflito não sobrescreve alterações silenciosamente.

## 5. Estados de interface e requisitos não funcionais

- Carregamento tem indicação textual; estado vazio explica ausência e próxima ação. Erro parcial preserva blocos válidos e permite recuperação localizada.
- Dados atrasados exibem atualização; acesso negado não revela o conteúdo. Falha de rede não gera sucesso fictício nem repetição cega de comando.
- Filtros e contexto acompanham a navegação. Listas extensas usam paginação; troca de contexto descarta respostas de consultas antigas.
- Teclado, foco visível, rótulos, erros ligados aos campos e informação independente de cores são obrigatórios. Em telas estreitas, manter conteúdo e ações críticos acessíveis.
- Metas quantitativas de desempenho serão medidas no piloto; diferenciar espera local e processamento externo.

## 6. Stories e sprints

Estimativas relativas e provisórias. Sprints indicam sequência, sem calendário ou capacidade contratada. Dependências do mesmo sprint exigem execução sequencial. A disponibilidade dos domínios acima precede a story que os utiliza.

### US-22-01 — Configurar fontes e importação inicial

**Sprint:** S04
**Etapa:** F02
**Prioridade:** P0
**Pontos:** 5
**Dependências:** Nenhuma story interna; observar dependências de capacidade.

Como administrador, quero conectar ou importar dados, para viabilizar o diagnóstico.

**Critérios de aceitação:**

1. Dada conexão autorizada, quando consulto capacidade, então vejo leitura/escrita e restrições comprovadas.
2. Dado arquivo com linhas inválidas, quando pré-visualizo, então erros são localizados antes de confirmar importação.

**Tarefas:** Criar inventário de fontes, prévia/mapeamento e estado de sincronização.

**Evidência de entrega:** Fonte de leitura e importação com linhas válidas/inválidas demonstradas.

### US-22-02 — Gerenciar usuários e escopos

**Sprint:** S12
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-22-01; observar dependências de capacidade.

Como administrador, quero conceder acesso por responsabilidade, para proteger a operação.

**Critérios de aceitação:**

1. Dado operador autorizado, quando atribuo conta e papel, então seu acesso corresponde ao escopo.
2. Dado usuário sem administração, quando tenta elevar privilégio, então o servidor nega e registra tentativa.

**Tarefas:** Construir gestão de papéis, revisão de escopo e revogação.

**Evidência de entrega:** Permissão concedida e elevação indevida recusada.

### US-22-03 — Configurar autonomia e limites

**Sprint:** S13
**Etapa:** F07
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-22-02; observar dependências de capacidade.

Como gestor, quero definir regras persistentes, para evitar aprovações repetidas e gastos indevidos.

**Critérios de aceitação:**

1. Dado teto e validade definidos, quando salvo regra, então prévia mostra ações cobertas e exclusões.
2. Dada regra que excede minha competência, quando salvo, então recebo recusa sem ampliar acesso.

**Tarefas:** Editor de política, simulação de aplicabilidade e orçamentos separados.

**Evidência de entrega:** Regra testada em ação coberta e não coberta, com versão auditada.

### US-22-04 — Habilitar expansão entre contextos

**Sprint:** S22
**Etapa:** F15
**Prioridade:** P1
**Pontos:** 5
**Dependências:** US-22-03; observar dependências de capacidade.

Como administrador, quero gerenciar contas e marketplaces adicionais, para expandir sem misturar dados.

**Critérios de aceitação:**

1. Dado segundo contexto autorizado, quando alterno, então dados, moeda e permissões são recarregados.
2. Dada proposta da primeira conta aberta, quando mudo conta, então não posso executá-la no novo contexto.

**Tarefas:** Configurar contextos, reconectar fontes e testar isolamento em navegação e comandos.

**Evidência de entrega:** Dois contextos com SKU igual, moedas distintas e execução cruzada impedida.

## 7. Validação e Definition of Done

Demonstrar os cenários das quatro stories, autorização no servidor, troca de contexto, estados indisponíveis e navegação por teclado. Registrar resultados por story e divergências. Não executar mudanças externas de demonstração sem autorização.

Concluir somente com critérios aceitos, contratos documentados, falhas demonstradas e eventos auditáveis. Módulos futuros permanecem indisponíveis até suas dependências; dados simulados precisam de identificação.

**Premissas a validar:** fontes acessíveis, papéis humanos, volumes e cobertura das integrações. Mudanças nessas premissas reabrem as stories afetadas antes de ampliar o escopo.

