# SPEC-14 — Lista de produtos e dossiê individual

**Status:** PLANEJADO — especificação proposta, sem implementação ou integração validada.
**Versão:** 1.0 — 8 de dezembro de 2026.
**Fonte conceitual:** seções 5, 13, 15, 20 e 28.
**Rota proposta:** `/produtos; /produtos/:productId`.
**Dependências de capacidade:** SPEC-01, SPEC-02, SPEC-03, SPEC-04 e SPEC-09.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## 1. Objetivo e fronteira

**Componentes reutilizáveis:** SPEC-39, SPEC-41, SPEC-42, SPEC-44 e SPEC-47. Abas especializadas entram conforme o módulo de domínio; não simular valores para preencher módulos futuros.

Oferecer um centro de controle por produto, distinguindo ficha comercial, item de catálogo e oferta. O gestor deve identificar o estado conhecido, as fontes e as pendências de cada objeto relacionado.

**Inclui:** Lista pesquisável, ficha validada, identificadores, ofertas, arquivos, situação, plano e histórico; abas avançadas evoluem com seus módulos.

**Não inclui:** Editor completo de listing, cálculo financeiro e gestão de campanhas, tratados nas páginas especializadas.

## 2. Elementos da página

| Elemento | Conteúdo e regra |
|---|---|
| E-14-01 — Lista | Busca por nome, marca, ASIN e SKU; filtros de oferta, pendência e responsável. |
| E-14-02 — Cabeçalho | Produto, contexto, estado conhecido de cadastro e disponibilidade com fonte. |
| E-14-03 — Ficha | Atributo, unidade, valor, origem e validação; separar fato e sugestão. |
| E-14-04 — Identificadores | Relações produto/ASIN/SKU e ofertas por conta/marketplace. |
| E-14-05 — Abas e plano | Listing, descoberta, Custom, logística, economia, Ads, casos e histórico; explicar módulos indisponíveis. |

## 3. Requisitos funcionais e permissões

- **RF-14-01:** ASIN não implica unicidade global da oferta.
- **RF-14-02:** Estado desconhecido não equivale a ativo ou indisponível.
- **RF-14-03:** Validação de fato exige competência e evidência.
- **RF-14-04:** Módulos futuros não recebem valores fictícios.

Leitura exige acesso à conta e ao objeto; alterações exigem competência específica reaplicada no servidor. Links profundos não contornam restrições. A interface informa o motivo de uma ação indisponível sem expor informações de outra conta.

## 4. Dados, contratos e estados

Product, CatalogItem, SellerOffer, ProductFact, Asset e CaseReference; fatos propostos, validados, contraditórios ou desatualizados.

**Contrato interno proposto:** ListarProdutos(contexto, query, filters, cursor); ConsultarDossie(productId, contexto); ProporFato(productId, value, evidenceIds, expectedVersion); ValidarFato(factId, decision).

Estes contratos descrevem a aplicação Team Amazon, sem afirmar endpoints externos disponíveis. Consultas carregam contexto autorizado; comandos carregam correlação e versão esperada. Conflito não sobrescreve alterações silenciosamente.

## 5. Estados de interface e requisitos não funcionais

- Carregamento tem indicação textual; estado vazio explica ausência e próxima ação. Erro parcial preserva blocos válidos e permite recuperação localizada.
- Dados atrasados exibem atualização; acesso negado não revela o conteúdo. Falha de rede não gera sucesso fictício nem repetição cega de comando.
- Filtros e contexto acompanham a navegação. Listas extensas usam paginação; troca de contexto descarta respostas de consultas antigas.
- Teclado, foco visível, rótulos, erros ligados aos campos e informação independente de cores são obrigatórios. Em telas estreitas, manter conteúdo e ações críticos acessíveis.
- Metas quantitativas de desempenho serão medidas no piloto; diferenciar espera local e processamento externo.

## 6. Stories e sprints

Estimativas relativas e provisórias. Sprints indicam sequência, sem calendário ou capacidade contratada. Dependências do mesmo sprint exigem execução sequencial. A disponibilidade dos domínios acima precede a story que os utiliza.

### US-14-01 — Buscar e filtrar produtos

**Sprint:** S12
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 3
**Dependências:** Nenhuma story interna; observar dependências de capacidade.

Como operador, quero encontrar produto por nome, ASIN ou SKU, para investigar o objeto correto.

**Critérios de aceitação:**

1. Dado SKU igual em contas distintas, quando busco no contexto atual, então somente ofertas autorizadas são retornadas.
2. Dado filtro sem resultados, quando consulto, então vejo filtros ativos e opção de limpar.

**Tarefas:** Criar busca normalizada, lista por cursor e status contextual.

**Evidência de entrega:** Pesquisa com SKU repetido e filtros preservados ao voltar do detalhe.

### US-14-02 — Exibir ficha e identificadores

**Sprint:** S12
**Etapa:** F06
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-14-01; observar dependências de capacidade.

Como gestor, quero distinguir produto, catálogo e oferta, para evitar ações no objeto errado.

**Critérios de aceitação:**

1. Dado produto com duas ofertas, quando abro vínculos, então vejo ASIN, SKU, conta e marketplace de cada relação.
2. Dado vínculo inconsistente, quando abro ficha, então ele aparece como pendência sem correção silenciosa.

**Tarefas:** Montar dossiê agregado, mapa de vínculos e origem dos atributos.

**Evidência de entrega:** Produto com duas ofertas e divergência identificável por evidência.

### US-14-03 — Validar fatos com comprovações

**Sprint:** S14
**Etapa:** F07
**Prioridade:** P0
**Pontos:** 5
**Dependências:** US-14-02; observar dependências de capacidade.

Como responsável por produto, quero confirmar atributos com evidências, para sustentar conteúdo fiel.

**Critérios de aceitação:**

1. Dado peso com documento, quando valido, então valor, unidade, autor e evidência são registrados.
2. Dada edição concorrente de dimensão, quando salvo versão antiga, então conflito impede sobrescrita.

**Tarefas:** Criar editor factual, associação de ativos e validação por versão.

**Evidência de entrega:** Histórico de proposta, validação e conflito de atributo.

### US-14-04 — Conectar plano, histórico e módulos

**Sprint:** S14
**Etapa:** F07
**Prioridade:** P0
**Pontos:** 3
**Dependências:** US-14-03; observar dependências de capacidade.

Como gestor, quero navegar aos trabalhos do produto, para acompanhar sua evolução.

**Critérios de aceitação:**

1. Dado caso vinculado, quando abro plano, então vejo responsável, próxima ação e situação.
2. Dado Ads não habilitado, quando abro aba, então recebo explicação sem métricas inventadas.

**Tarefas:** Criar links contextuais, timeline paginada e estados por capacidade.

**Evidência de entrega:** Percurso produto-caso-evidência e aba futura desativada demonstrados.

## 7. Validação e Definition of Done

Demonstrar os cenários das quatro stories, autorização no servidor, troca de contexto, estados indisponíveis e navegação por teclado. Registrar resultados por story e divergências. Não executar mudanças externas de demonstração sem autorização.

Concluir somente com critérios aceitos, contratos documentados, falhas demonstradas e eventos auditáveis. Módulos futuros permanecem indisponíveis até suas dependências; dados simulados precisam de identificação.

**Premissas a validar:** fontes acessíveis, papéis humanos, volumes e cobertura das integrações. Mudanças nessas premissas reabrem as stories afetadas antes de ampliar o escopo.

