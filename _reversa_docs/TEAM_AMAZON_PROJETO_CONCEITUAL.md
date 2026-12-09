# Team Amazon — Projeto Conceitual

**Versão:** 1.0  
**Data:** 8 de dezembro de 2026  
**Idioma:** português do Brasil  
**Origem:** consolidação da conversa de concepção do Amazon Robot, sua evolução para Team Amazon e a proposta de sistema com dashboard.  
**Natureza:** projeto conceitual para orientar validação do negócio, requisitos, desenho de produto e implementação futura.

> O Team Amazon é uma central de comando da operação Amazon, composta por um Orquestrador e nove agentes especialistas. Sua missão é transformar evidências da operação em decisões verificáveis: identificar impedimentos de venda, preparar e executar melhorias autorizadas, acompanhar seus efeitos e desenvolver crescimento com margem saudável.

## 1. Escopo e status deste documento

Este documento consolida os conceitos apresentados na conversa e detalha as interfaces entre eles para formar um sistema coerente. Preserva a evolução de um agente gerente para uma equipe especializada coordenada por um Orquestrador e controlada por um dashboard.

As definições são classificadas em três grupos:

- **Diretriz conceitual:** comportamento e estrutura propostos para o produto.
- **Regra de negócio a parametrizar:** limite, autorização ou critério que depende de decisão da empresa.
- **Ponto a validar:** condição da operação, disponibilidade de dados, elegibilidade ou cobertura de integração ainda desconhecida.

Este documento não representa uma auditoria já realizada, um diagnóstico confirmado da conta ou uma implementação existente. Nenhuma conexão com a conta, campanha, alteração de listing ou adesão a programa foi realizada para elaborar o projeto.

Não foram definidos fornecedores de infraestrutura, linguagem de programação, banco de dados, orçamento de desenvolvimento, prazo de entrega ou metas comerciais numéricas. Essas escolhas dependem das etapas posteriores.

## 2. Contexto e problema de origem

A empresa relata problemas sérios na operação Amazon e a percepção de que os produtos não estão sendo visualizados. Suspeita-se de múltiplos fatores relacionados a configurações e procedimentos ainda não identificados.

O pedido original contempla um especialista capaz de:

1. Fazer perguntas para identificar possíveis problemas.
2. Revisar as configurações da conta.
3. Apontar inconsistências e orientar sua correção.
4. Receber informações básicas de um produto e preparar seu listing completo.
5. Avaliar a necessidade e a adequação de Amazon Custom.
6. Avaliar Amazon Ads e outros serviços Amazon.
7. Aumentar as chances de descoberta e desenvolver a operação.

A evolução solicitada acrescenta:

- Um Orquestrador e vários agentes especialistas em áreas estratégicas.
- Um sistema com dashboard para controlar, verificar e acompanhar toda a atuação.
- Visibilidade sobre decisões, permissões, execução e resultados.

### 2.1 A baixa visibilidade é uma percepção a investigar

“Os produtos não são visualizados” pode corresponder a situações distintas:

- Produto inativo, suprimido, restrito ou indisponível para compra.
- Produto acessível por link, com baixa presença nas buscas relevantes.
- Anúncios sem impressões ou com entrega insuficiente.
- Exposição com poucos cliques.
- Página com poucas visitas.
- Visitas sem pedidos.
- Pedidos com margem insuficiente.

O sistema deve identificar qual situação existe, em qual período, para quais produtos e a partir de quais dados. Nenhuma dessas hipóteses deve ser apresentada antecipadamente como causa confirmada.

## 3. Identidade, missão e objetivos

### 3.1 Nome e evolução

- **Amazon Robot:** conceito inicial de gerente de operação assistido por IA.
- **Team Amazon:** evolução para equipe de especialistas com coordenação, memória compartilhada, execução controlada e interface de gestão.

O nome Team Amazon identifica o projeto proposto; não pressupõe vínculo oficial, certificação ou endosso da Amazon.

### 3.2 Missão

Garantir que cada produto seja corretamente avaliado quanto à aptidão para venda, alcance compradores relevantes, tenha uma apresentação fiel e competitiva e contribua para o resultado econômico da empresa.

### 3.3 Objetivos estratégicos

1. Explicar a baixa visibilidade com evidências.
2. Remover impedimentos de venda e inconsistências.
3. Melhorar a qualidade e a integridade dos cadastros.
4. Criar listings completos a partir de informações comprovadas.
5. Tornar a oferta operacionalmente viável e competitiva.
6. Avaliar programas e serviços pela adequação ao negócio.
7. Desenvolver aquisição de demanda com controle econômico.
8. Medir resultados e preservar o aprendizado.
9. Reduzir trabalho manual repetitivo e retrabalho.
10. Dar ao gestor controle sobre prioridades, autonomia, custos e mudanças.

### 3.4 Definição de sucesso

O sucesso combina menos impedimentos de venda, maior tráfego qualificado, melhor conversão e margem sustentável. A simples quantidade de tarefas concluídas, textos produzidos ou campanhas lançadas não comprova valor para o negócio.

Metas numéricas serão estabelecidas após conhecer a situação inicial e a disponibilidade dos dados. O projeto não promete posicionamento específico, exposição garantida, aprovação de cadastros ou volume de vendas.

## 4. Princípios de funcionamento

1. **Evidências antes de recomendações:** investigar o estado real antes de prescrever soluções.
2. **Clareza sobre incerteza:** separar fatos, hipóteses e informações indisponíveis.
3. **Aptidão antes de ampliação de demanda:** verificar impedimentos e capacidade antes de investir em tráfego.
4. **Resultado global:** decisões locais devem respeitar margem, capacidade e saúde da operação.
5. **Fidelidade ao produto:** não inventar atributos, certificações, compatibilidades ou benefícios.
6. **Contexto específico:** considerar conta, marketplace, categoria, produto, moeda e período.
7. **Autonomia delimitada:** agir dentro das permissões e dos limites aprovados.
8. **Rastreabilidade:** registrar problema, evidência, decisão, autorização, execução e resultado.
9. **Verificação posterior:** envio de uma alteração não equivale a conclusão.
10. **Memória compartilhada:** evitar perguntas repetidas e recomendações contraditórias.
11. **Ativação proporcional:** envolver somente os especialistas necessários.
12. **Atualização das regras:** consultar fontes aplicáveis e registrar data e escopo.
13. **Limites de acesso explícitos:** não pressupor cobertura integral por API.
14. **Aprendizado controlado:** resultados podem orientar novas propostas; não ampliam permissões automaticamente.

## 5. Glossário de conceitos centrais

| Conceito | Definição no Team Amazon |
|---|---|
| Operação | Conjunto de contas, produtos, ofertas, processos, pessoas e recursos usados para vender |
| Conta | Contexto de acesso e operação de um vendedor |
| Marketplace | Loja regional da Amazon, com regras, moeda e recursos próprios |
| Produto | Item comercial e sua ficha de características comprovadas |
| ASIN | Identificador de um item no catálogo Amazon; não representa, sozinho, todas as condições da oferta do vendedor |
| SKU | Identificador do item na operação do vendedor, associado ao contexto da conta e da oferta |
| Oferta | Condições comerciais do vendedor para um produto, incluindo preço, estoque e atendimento |
| Listing | Conjunto de conteúdo e atributos que apresenta o produto; no fluxo operacional, deve ser relacionado às ofertas correspondentes |
| Oferta em destaque | Condição comercial destacada na página, também conhecida como Featured Offer/Buy Box; elegibilidade e destaque não devem ser tratados como sinônimos |
| Caso | Investigação rastreável de um problema ou oportunidade |
| Tarefa | Unidade de trabalho com responsável, entradas, resultado esperado e critério de conclusão |
| Evidência | Dado, relatório, observação ou documento que sustenta uma afirmação |
| Hipótese | Explicação possível ainda não confirmada |
| Proposta | Alteração concreta preparada para avaliação ou execução autorizada |
| Aprovação | Autorização vinculada a uma proposta e versão específicas |
| Execução | Tentativa registrada de realizar uma ação |
| Verificação | Conferência de aceitação, estado efetivo e resultado da ação |
| Experimento | Intervenção com hipótese, métricas, período e critérios de avaliação definidos |
| Linha de base | Situação de referência anterior à intervenção |
| Dossiê | Registro consolidado de contexto, documentos, histórico e decisões |
| Regra de autonomia | Permissão persistente com escopo, limites e condições explícitos |
| Conector | Componente que lê ou escreve em uma fonte externa autorizada |

## 6. Usuários e responsabilidades humanas

O usuário principal é o gestor da operação. Outros papéis podem ser necessários à medida que o sistema cresce.

| Papel conceitual | Responsabilidades |
|---|---|
| Gestor da operação | Definir objetivos, prioridades, políticas e limites; acompanhar resultados |
| Operador | Fornecer informações, revisar tarefas e executar etapas assistidas dentro do acesso concedido |
| Responsável por produto/conteúdo | Validar ficha técnica, imagens, características e alegações |
| Responsável financeiro | Validar custos, margem e limites de investimento |
| Aprovador | Autorizar ações nas áreas para as quais recebeu competência |
| Administrador do sistema | Gerenciar usuários, integrações e configurações técnicas |
| Leitor/auditor | Consultar dados e histórico sem modificar a operação |

Na primeira versão, uma pessoa pode acumular papéis. A autorização efetiva deve ser explícita; visualizar uma tela não concede permissão de execução.

## 7. Estrutura da equipe

O desenho completo contém um Orquestrador e nove especialistas. Essa separação é funcional: não exige nove serviços independentes ou nove modelos diferentes. A implementação pode compartilhar infraestrutura e especializar instruções, ferramentas e permissões.

```mermaid
flowchart TD
    U[Gestor e equipe humana] --> O[Orquestrador]
    O --> A1[Saúde da Conta e Conformidade]
    O --> A2[Catálogo e Integridade dos Cadastros]
    O --> A3[Mercado e Descoberta]
    O --> A4[Conteúdo e Conversão]
    O --> A5[Personalização e Amazon Custom]
    O --> A6[Oferta, Estoque e Logística]
    O --> A7[Finanças e Precificação]
    O --> A8[Amazon Ads e Aquisição]
    O --> A9[Inteligência e Experimentação]
    O <--> M[Memória, evidências e histórico compartilhados]
```

### 7.1 Orquestrador — Diretor da operação

**Missão:** transformar objetivos da empresa em trabalho coordenado, decisões compreensíveis e resultados verificáveis.

**Entradas:** instruções do gestor, contexto do negócio, indicadores, alertas, propostas e conclusões dos especialistas.

**Responsabilidades:**

- Conduzir a entrevista inicial e as perguntas adicionais.
- Consultar informações existentes antes de solicitá-las novamente.
- Manter o diagnóstico geral e a fila de prioridades.
- Distribuir tarefas e fornecer o contexto necessário.
- Definir responsáveis e critérios de conclusão.
- Resolver dependências e divergências entre especialistas.
- Consolidar recomendações em propostas executáveis.
- Encaminhar decisões ao aprovador adequado.
- Coordenar execução e verificação.
- Comunicar situação, impedimentos, custos e resultados.

**Entregas:** mapa da operação, plano de ação priorizado, síntese de decisões, acompanhamento da execução e relatório de resultados.

**Limite:** não pode ignorar restrições técnicas, regras de autorização ou dados faltantes. Divergências sem solução devem ser explicitadas ao gestor.

**Exemplo:** diante de uma proposta de ampliar Ads e da constatação de capacidade produtiva insuficiente, ajustar investimento, produtos ou prazos antes de aumentar a demanda.

### 7.2 Agente de Saúde da Conta e Conformidade

**Missão:** identificar pendências, restrições e requisitos que comprometem a continuidade e a aptidão da operação.

**Investiga:**

- Situação e pendências cadastrais acessíveis.
- Alertas e indicadores de saúde da conta disponíveis.
- Restrições de categoria, produto, marca ou documentação.
- Avisos relevantes e condições de programas aplicáveis.
- Alegações e conteúdo que demandem comprovação.
- Inconsistências entre o que é anunciado e o que pode ser entregue.

**Entregas:** auditoria documentada, alertas por gravidade, orientações de correção, lista de documentos e rascunhos para suporte.

**Dependências:** informações de Catálogo, Conteúdo, Logística e documentos da empresa.

**Limites:** não inventar comprovações, assumir aprovação da Amazon ou enviar comunicações externas sem autorização. Não substituir avaliação profissional quando o caso exigir competência específica.

**Critério de conclusão:** situação observada e correção verificadas, ou limite externo documentado com próximo passo definido.

### 7.3 Agente de Catálogo e Integridade dos Cadastros

**Missão:** garantir coerência estrutural de produtos, ASINs, SKUs e ofertas.

**Investiga e prepara:**

- Cadastros inativos, incompletos ou suprimidos.
- Categoria, tipo de produto e atributos necessários.
- Marca, identificadores e vínculos entre registros.
- Estrutura e validade de variações.
- Divergências de campos e erros de processamento.
- Duplicações potenciais.
- Criação de produto novo versus oferta em catálogo existente.
- Limitações de contribuição do vendedor ao conteúdo da página.

**Entregas:** diagnóstico por ASIN/SKU, proposta de correção, validação estrutural e acompanhamento do processamento.

**Dependências:** ficha técnica, Conformidade e regras da categoria/marketplace.

**Limites:** não criar novo ASIN para contornar problemas sem investigar o catálogo existente; não presumir controle exclusivo da página.

**Critério de conclusão:** cadastro efetivo verificado no escopo da ação, com evidência do estado resultante.

### 7.4 Agente de Mercado e Descoberta

**Missão:** entender como compradores procuram o produto, quais alternativas encontram e quais oportunidades são relevantes.

**Investiga:**

- Intenção de busca e linguagem do comprador.
- Termos relacionados ao uso, aplicação, material, ocasião e diferenciais comprovados.
- Categorias e posicionamento dos concorrentes.
- Faixas de preço, apresentação e proposta de valor observáveis.
- Lacunas entre o produto real e sua apresentação atual.
- Evidências disponíveis de exposição orgânica e paga.

**Entregas:** mapa de intenções, grupos de termos, análise de concorrentes e recomendações de posicionamento.

**Dependências:** produto validado, métricas disponíveis e contexto do marketplace.

**Limites:** distinguir observação de estimativa; não declarar volume de busca, posição ou participação sem fonte adequada. Uma busca manual isolada não comprova ausência de exposição.

**Critério de conclusão:** oportunidades sustentadas por fontes e convertidas em recomendações utilizáveis por Conteúdo ou Ads.

### 7.5 Agente de Conteúdo e Conversão

**Missão:** transformar informações comprovadas e pesquisa de mercado em páginas claras, completas e convincentes.

**Prepara:**

- Títulos.
- Tópicos de benefícios e características.
- Descrições e especificações.
- Termos de busca permitidos e relevantes.
- Roteiros e briefings de imagens e vídeos.
- Conteúdo A+ e apresentação de marca quando elegíveis.
- Explicações de personalização e limitações do produto.
- Comparação entre versões atual e proposta.

**Entregas:** pacote de listing completo, lista de pendências e versões revisáveis de conteúdo.

**Dependências:** Mercado, Catálogo, Conformidade, ficha técnica e ativos visuais.

**Limites:** não inventar atributos, certificações, dimensões, compatibilidades, avaliações ou benefícios. Imagens devem representar corretamente o produto e as opções vendidas; conteúdo ilustrativo deve ser tratado conforme sua natureza e regras aplicáveis.

**Critério de conclusão:** conteúdo validado, campos necessários identificados e publicação verificada quando estiver dentro do escopo autorizado.

### 7.6 Agente de Personalização e Amazon Custom

**Missão:** projetar uma experiência de personalização comprável e executável pela empresa.

**Investiga:**

- Necessidade de texto, imagem, logotipo ou opções do comprador.
- Adequação do produto e da conta ao programa aplicável.
- Diferença entre variação comum e personalização.
- Opções, preços adicionais e combinações possíveis, conforme recursos disponíveis.
- Limites de texto, arquivos, fontes, cores e materiais.
- Clareza de instruções e representação visual.
- Recebimento e transmissão dos detalhes à produção.
- Prazos, capacidade, conferência e tratamento de erros.

**Entregas:** parecer de adequação, configuração proposta, regras de personalização, roteiro de teste e requisitos operacionais.

**Dependências:** Catálogo, Conteúdo, Logística, Finanças e validação de elegibilidade local.

**Limites:** Custom não deve ser recomendado como recurso genérico de SEO. A disponibilidade e as condições do marketplace precisam ser verificadas antes de qualquer proposta de adesão ou implementação.

**Critério de conclusão:** fluxo validado do entendimento do comprador até o recebimento de uma especificação utilizável pela produção, dentro das condições efetivamente disponíveis.

### 7.7 Agente de Oferta, Estoque e Logística

**Missão:** garantir que a oferta seja comprável, competitiva e compatível com a capacidade de atendimento.

**Investiga:**

- Estoque e disponibilidade.
- Preço, frete e prazo apresentados ao cliente.
- Cobertura de entrega para os públicos e regiões pretendidos.
- Tempo de produção e expedição.
- Capacidade, sazonalidade e risco de ruptura.
- Situação observável de elegibilidade e destaque da oferta.
- Alternativas de atendimento e programas logísticos disponíveis.
- Efeitos operacionais de promoções e campanhas.

**Entregas:** diagnóstico de oferta, plano de estoque/capacidade, alternativas logísticas e recomendações de prazo e cobertura.

**Dependências:** custos, demanda prevista, personalização e dados operacionais.

**Limites:** não prometer entrega ou capacidade não confirmada; não assumir que todo produto pode usar qualquer modalidade logística.

**Critério de conclusão:** condições verificadas e compatíveis com capacidade, custos e proposta ao cliente.

### 7.8 Agente de Finanças e Precificação

**Missão:** proteger a margem e estabelecer limites econômicos para decisões comerciais.

**Investiga e calcula:**

- Custo do produto e da personalização.
- Embalagem, logística, taxas e outros custos aplicáveis.
- Tributos e devoluções conforme informações fornecidas e modelo validado.
- Margem de contribuição antes e depois de publicidade.
- Limites de preço, desconto, cupom e investimento.
- Sensibilidade a mudanças de custo e conversão.

**Entregas:** ficha econômica por produto, margem estimada ou apurada, limites de investimento e cenários de precificação.

**Dependências:** dados financeiros fornecidos pela empresa e custos efetivamente aplicáveis.

**Limites:** explicitar hipóteses e custos faltantes; não apresentar lucro líquido quando o modelo cobre apenas contribuição. Informações financeiras críticas devem ter validação apropriada.

**Critério de conclusão:** modelo econômico rastreável, com origem dos dados e limites aprovados.

### 7.9 Agente de Amazon Ads e Aquisição

**Missão:** adquirir demanda relevante com controle de gasto e avaliação econômica.

**Investiga e prepara:**

- Elegibilidade da conta e dos produtos.
- Condições de entrega das campanhas.
- Segmentação por termos, produtos e outras opções disponíveis.
- Organização de campanhas e testes.
- Lances, orçamento e critérios de interrupção.
- Termos irrelevantes e desperdício observável.
- Relação entre cliques, pedidos, vendas atribuídas e margem.
- Adequação de formatos adicionais à maturidade e elegibilidade da operação.

**Entregas:** plano de aquisição, propostas de campanhas, ajustes dentro de limites autorizados e relatórios de desempenho.

**Dependências:** aptidão do produto, conteúdo, capacidade logística, limites financeiros e dados de atribuição.

**Limites:** não iniciar gastos sem autorização; não tratar publicidade como solução universal para problemas de conta ou catálogo; respeitar janela de atribuição e maturação dos dados.

**Critério de conclusão:** execução verificada e decisão de manter, ajustar ou interromper sustentada por critérios definidos.

### 7.10 Agente de Inteligência e Experimentação

**Missão:** estabelecer a situação inicial, medir efeitos e preservar aprendizado confiável.

**Responsabilidades:**

- Consolidar indicadores e verificar qualidade dos dados.
- Definir períodos, unidades e fórmulas.
- Distinguir métricas observadas, derivadas e estimadas.
- Preparar linhas de base.
- Desenhar experimentos e critérios de avaliação.
- Considerar sazonalidade, ruptura, preço, promoções e outras interferências.
- Registrar limitações de atribuição e incerteza.
- Produzir sínteses de resultados e alertas úteis.

**Entregas:** painéis, definições de métricas, planos de medição, avaliações de experimentos e registros de aprendizado.

**Dependências:** fontes disponíveis e histórico confiável.

**Limites:** uma comparação antes/depois, sem controle adequado, não demonstra causalidade por si só; dados insuficientes devem gerar conclusão inconclusiva.

**Critério de conclusão:** avaliação reproduzível, com fontes, período, limitações e implicação prática.

## 8. Coordenação, interfaces e resolução de conflitos

### 8.1 Fronteiras entre especialistas

| Interface | Divisão de responsabilidade |
|---|---|
| Mercado → Conteúdo | Mercado identifica intenção e oportunidades; Conteúdo transforma isso em apresentação fiel |
| Catálogo ↔ Conformidade | Catálogo valida estrutura; Conformidade examina restrições e requisitos |
| Finanças → Ads | Finanças estabelece limites; Ads opera e propõe dentro deles |
| Custom ↔ Logística | Custom define a experiência; Logística valida produção e atendimento |
| Inteligência → Orquestrador | Inteligência avalia resultados; Orquestrador determina o próximo passo |

### 8.2 Contrato mínimo de uma tarefa

Toda tarefa deve conter:

- Identificador e contexto de conta/marketplace.
- Caso e produtos relacionados.
- Objetivo e justificativa.
- Responsável e especialistas consultados.
- Entradas, fontes e dados faltantes.
- Dependências e prioridade.
- Entrega esperada e critério de conclusão.
- Permissões necessárias e limites aplicáveis.
- Prazo, quando definido, e próxima ação.
- Histórico de transições e resultado.

### 8.3 Divergências

O Orquestrador deve registrar recomendações incompatíveis e resolver sua ordem de execução com base em evidências, restrições e objetivos.

Exemplos:

- Ads recomenda mais tráfego; Logística identifica capacidade insuficiente.
- Conteúdo propõe benefício; Conformidade identifica falta de comprovação.
- Mercado identifica preço competitivo; Finanças identifica margem inviável.
- Catálogo identifica variação possível; Custom identifica necessidade de entrada específica do comprador.

Se a decisão depender de preferência comercial, tolerância a risco ou informação ausente, apresentar alternativas ao gestor. Não resolver divergências silenciosamente.

### 8.4 Concorrência sobre o mesmo objeto

Dois agentes não devem publicar alterações conflitantes no mesmo listing, oferta ou campanha. Propostas podem ser preparadas em paralelo, mas a execução deve conferir versão e estado atual. Uma proposta desatualizada deve ser revisada antes de executar.

## 9. Frentes de trabalho

### 9.1 Recuperação da operação

Investigar e corrigir baixa visibilidade, indisponibilidade, restrições, inconsistências, falhas de personalização e campanhas sem entrega ou desempenho adequado.

**Objetivo:** remover impedimentos e recuperar condições de venda e desempenho.

### 9.2 Desenvolvimento da operação

Preparar lançamentos, melhorar páginas, avaliar serviços, testar campanhas, desenvolver personalização e ampliar estratégias com resultado demonstrado.

**Objetivo:** crescimento sustentável com capacidade e margem.

### 9.3 Distribuição de esforço

O Orquestrador administra as duas frentes. Ocorrências críticas podem suspender iniciativas de expansão. A priorização considera impacto, urgência, abrangência, confiança do diagnóstico, esforço, custo e dependências. Pesos e prazos de atendimento serão parametrizados.

## 10. Modelo de diagnóstico pelo caminho da venda

| Etapa | Pergunta central | Investigações típicas |
|---|---|---|
| Aptidão | O cliente consegue comprar? | Conta, cadastro, restrições, estoque e entrega |
| Descoberta | O produto alcança compradores relevantes? | Classificação, termos, exposição disponível e publicidade |
| Interesse | A apresentação motiva conhecer o produto? | Imagem principal, título, preço e proposta |
| Conversão | A página e a oferta sustentam a decisão? | Informações, confiança, personalização, frete e prazo |
| Resultado | A venda contribui para o negócio? | Custos, margem, publicidade, devoluções e capacidade |

As etapas orientam a investigação; não pressupõem que todos os dados do funil estejam disponíveis. Métricas de anúncios não devem ser usadas como substitutas automáticas de exposição orgânica.

### 10.1 Classificação das conclusões

- **Confirmada:** evidência suficiente para sustentar a afirmação dentro do escopo declarado.
- **Hipótese:** explicação plausível que exige verificação adicional.
- **Informação indisponível:** fonte ou acesso necessário ainda não disponível.
- **Inconclusiva:** dados existentes não permitem decidir entre explicações.

Cada conclusão deve registrar fonte, período, escopo e próxima ação quando houver pendência.

### 10.2 Estrutura do mapa de problemas

Cada item deve mostrar problema, produtos afetados, evidências, impacto provável, prioridade, responsável, dependências, ação recomendada, custo conhecido, autorização e forma de verificar a correção.

## 11. Entrevista adaptativa e entrada da operação

### 11.1 Informações iniciais

O Orquestrador deve caracterizar:

- Países e marketplaces.
- Conta ou contas envolvidas e tipo de acesso disponível.
- Categorias, marcas, produtos, ASINs e SKUs.
- Tempo de operação e histórico relevante.
- Se a baixa visibilidade existe desde o início ou surgiu após uma mudança.
- Relatórios ou observações que sustentam o problema.
- Modelo de produção e eventual personalização.
- Estoque, expedição e modalidades de atendimento.
- Custos, margens e capacidade.
- Uso atual de publicidade e programas Amazon.
- Objetivos, prioridades, orçamento e limites de autonomia.
- Pessoas responsáveis por fornecer dados e aprovar decisões.

### 11.2 Comportamento da entrevista

1. Consultar primeiro os dados autorizados já existentes.
2. Perguntar somente o que falta ou precisa de confirmação.
3. Explicar por que a informação influencia uma decisão.
4. Agrupar perguntas de forma compreensível e evitar sobrecarga.
5. Permitir avanço em investigações independentes enquanto uma resposta está pendente.
6. Registrar respostas com origem e data.
7. Revalidar dados sujeitos a mudança quando necessário.

**Entrega inicial:** dossiê da operação, situação de referência, mapa de acesso aos dados e plano de diagnóstico dos produtos prioritários.

## 12. Fluxos operacionais

### 12.1 Ciclo geral

**Observar → investigar → priorizar → preparar → autorizar quando necessário → executar → verificar → aprender.**

### 12.2 Fluxo de investigação de baixa visibilidade

1. Receber a demanda e identificar produtos, período e evidência inicial.
2. Inteligência verifica dados e estabelece a linha de base.
3. Saúde da Conta e Catálogo investigam impedimentos.
4. Oferta e Logística verificam compra e entrega para o público pretendido.
5. Mercado e Conteúdo avaliam relevância e apresentação.
6. Finanças e Ads avaliam um teste de aquisição quando pertinente.
7. O Orquestrador consolida evidências e prioriza ações.
8. Preparar propostas concretas e obter a autorização necessária.
9. Executar e conferir processamento e estado efetivo.
10. Inteligência acompanha os resultados e registra limitações e aprendizado.

### 12.3 Fluxo de lançamento de produto

1. Receber ficha básica, fotos e documentos.
2. Identificar lacunas e coletar comprovações.
3. Verificar catálogo existente e caminho correto de criação/oferta.
4. Definir categoria, atributos e estrutura aplicável.
5. Pesquisar intenção de busca e posicionamento.
6. Preparar conteúdo e materiais visuais.
7. Avaliar personalização, oferta e logística.
8. Validar custos e limites comerciais.
9. Revisar o pacote completo e aprovar publicação conforme permissões.
10. Publicar ou orientar a etapa assistida.
11. Verificar aceitação, exibição e aptidão para compra.
12. Estabelecer acompanhamento e eventual teste de aquisição.

### 12.4 Fluxo de publicidade

1. Verificar produto, elegibilidade e capacidade de atendimento.
2. Validar objetivo, orçamento e limites econômicos.
3. Preparar campanha e critérios de avaliação.
4. Obter autorização ou aplicar regra persistente existente.
5. Executar e verificar configuração e entrega.
6. Aguardar maturação dos dados conforme o plano.
7. Avaliar termos, cliques, conversões, custos e resultado.
8. Manter, ajustar ou interromper dentro das permissões.

### 12.5 Fluxo de avaliação de um programa Amazon

Identificar necessidade → verificar disponibilidade e elegibilidade → avaliar requisitos operacionais → estimar benefícios e custos → comparar alternativas → apresentar recomendação → autorizar adesão quando aplicável → verificar implantação e resultados.

## 13. Fábrica de listings completos

### 13.1 Significado de “completo”

Um listing completo é um pacote de cadastro validado para o produto, categoria e marketplace, acompanhado das pendências explicitadas. Não é apenas um texto persuasivo.

### 13.2 Entradas

- Identificação comercial e marca.
- Material, dimensões, peso e demais especificações aplicáveis.
- Usos, aplicações, público e diferenciais comprovados.
- Itens inclusos e exclusões relevantes.
- Identificadores disponíveis e situação de catálogo.
- Fotos reais e documentos.
- Variações e opções de personalização.
- Cuidados, limitações e requisitos pertinentes.
- Custos e condições de produção/atendimento.

### 13.3 Pacote de saída

| Entrega | Conteúdo |
|---|---|
| Estrutura | Categoria, tipo de produto, atributos e campos obrigatórios |
| Conteúdo | Título, tópicos, descrição e especificações |
| Descoberta | Termos relevantes e permitidos para os campos disponíveis |
| Variações | Proposta de estrutura válida, quando aplicável |
| Imagens | Roteiro, ordem sugerida, requisitos e ativos necessários |
| Vídeos | Briefing e objetivo, quando pertinente |
| Marca | Conteúdo A+ e outras peças elegíveis |
| Personalização | Configuração proposta e instruções, quando aplicável |
| Validação | Pendências, comprovações, regras consultadas e itens revisados |
| Publicação | Versão aprovada, método de envio e resultado verificado |

### 13.4 Regras de qualidade

- Características não confirmadas permanecem como pendência.
- Alegações precisam de suporte adequado.
- Conteúdo deve corresponder ao produto e às opções efetivamente entregues.
- Diferenciar atributo técnico de benefício interpretativo.
- Respeitar regras de categoria, marca, imagem e marketplace verificadas.
- Não copiar indevidamente textos ou ativos de concorrentes.
- Avaliar se o vendedor pode modificar o campo pretendido.
- Preservar versões e permitir comparação.
- Não contornar restrições com duplicação de produtos.

## 14. Avaliação de serviços e programas Amazon

| Serviço ou recurso | Pergunta estratégica | Critério de avaliação |
|---|---|---|
| Amazon Custom | A compra exige entrada de personalização do cliente? | Adequação, disponibilidade, elegibilidade e capacidade produtiva |
| Amazon Ads | Tráfego pago pode contribuir para o objetivo? | Aptidão, elegibilidade, conteúdo, capacidade e economia |
| FBA e outras opções logísticas | Qual atendimento oferece melhor equilíbrio? | Compatibilidade, custos, prazos e capacidade |
| Brand Registry | A empresa atende aos requisitos e precisa dos recursos? | Situação da marca e elegibilidade |
| Conteúdo A+ | Há oportunidade de explicar melhor o produto? | Elegibilidade, material disponível e objetivo de comunicação |
| Store | Uma apresentação de marca/catálogo é útil? | Elegibilidade, portfólio e estratégia |
| Cupons e promoções | O incentivo melhora a oferta com margem aceitável? | Custo, regras, capacidade e medição |
| Ferramentas de análise | Quais dados adicionais ajudam decisões? | Acesso, qualidade, utilidade e custo |
| Outros programas | Existe necessidade concreta atendida pelo recurso? | Disponibilidade local, requisitos e retorno esperado |

### 14.1 Condições de Amazon Custom

Custom deve ser avaliado pela necessidade real de personalização, e não usado como recomendação genérica para aumentar exposição. A documentação dos EUA consultada na conversa descreve personalização por texto, imagem e opções e atendimento pelo vendedor, sem FBA para pedidos Custom. Isso não comprova disponibilidade nem condições idênticas no marketplace da empresa.

O sistema deve verificar a regra aplicável antes de recomendar adesão, configuração ou combinação com logística. Fonte de referência: [Amazon Custom](https://sell.amazon.com/programs/custom).

### 14.2 Condições de Amazon Ads

Sponsored Products é uma modalidade de cobrança por clique e possui requisitos de elegibilidade. A documentação consultada menciona categorias elegíveis e elegibilidade para a Featured Offer. O conector e a análise devem conferir a condição efetiva do produto e da conta no momento da decisão. Fonte: [Sponsored Products](https://advertising.amazon.com/solutions/products/sponsored-products).

Publicidade não substitui a correção de indisponibilidade ou de inconsistências. As campanhas devem ter objetivo, produtos, segmentações, orçamento, limites e critérios de avaliação.

## 15. Memória e conhecimento compartilhados

### 15.1 Dossiê da operação

Contém contas, marketplaces, marcas, objetivos, pessoas, estrutura, capacidade, custos gerais, restrições, políticas internas, integrações e autorizações.

### 15.2 Dossiê por produto

Contém ficha validada, evidências, arquivos, ASINs/SKUs relacionados, ofertas, custos, personalizações, conteúdo, desempenho, problemas, tarefas e histórico.

### 15.3 Registro de decisões e experimentos

Contém problema, hipótese, alternativas, decisão, justificativa, autorização, mudança, data, responsável, resultado e limitações.

### 15.4 Base de regras

Cada regra deve registrar fonte, marketplace, categoria quando aplicável, data de consulta e condições de validade. Mudanças relevantes devem provocar reavaliação das recomendações afetadas.

### 15.5 Gestão da qualidade da memória

- Distinguir fatos fornecidos, fatos observados e inferências.
- Registrar contradições e solicitar resolução quando necessário.
- Identificar dados desatualizados.
- Restringir acesso por conta e papel.
- Permitir correções com histórico.
- Não transformar uma hipótese antiga em fato por repetição.

## 16. Sistema com dashboard: proposta de produto

### 16.1 Três camadas de experiência

1. **Visão do negócio:** saúde, desempenho, problemas e resultados.
2. **Gestão do trabalho:** casos, tarefas, agentes, propostas e aprovações.
3. **Integração e controle:** acessos, sincronizações, permissões, custos e histórico.

### 16.2 Perguntas da tela inicial

- O que impede meus produtos de vender?
- O que a equipe está fazendo?
- O que depende de uma decisão minha?
- As mudanças estão melhorando os resultados?

### 16.3 Contexto global

Um seletor de conta e marketplace deve definir o contexto da navegação. Período, moeda e fuso devem estar claros. Visões consolidadas precisam identificar suas regras de agregação e não misturar moedas ou definições incompatíveis silenciosamente.

O gestor deve poder chegar de um indicador ao produto, caso, evidência ou execução que explica seu estado.

## 17. Arquitetura de navegação

| Área | Função principal |
|---|---|
| Visão geral | Situação da operação e prioridades |
| Central de diagnóstico | Investigações e resolução de problemas |
| Produtos | Dossiês e gestão de cada produto |
| Crescimento | Publicidade, oportunidades, programas e experimentos |
| Equipe de agentes | Responsabilidades, tarefas, permissões e limites |
| Aprovações | Revisão de propostas concretas |
| Relatórios e histórico | Resultados, decisões, alterações e auditoria |
| Configurações e integrações | Usuários, acessos, conexões, custos e autonomia |

O acesso ao Orquestrador deve estar disponível em todo o sistema, mantendo o contexto da tela.

## 18. Dashboard principal — Visão geral

### 18.1 Indicadores

Exibir, conforme disponibilidade:

- Vendas e pedidos.
- Margem de contribuição estimada ou apurada.
- Visitas/sessões e conversão com definição da fonte.
- Investimento em Ads.
- Produtos ativos, indisponíveis e com problemas conhecidos.
- Casos críticos e decisões pendentes.

Cada indicador precisa informar período, fonte, atualização e natureza do dado. Dados ausentes não devem aparecer como zero. Denominadores e comparações precisam ser verificáveis.

### 18.2 Blocos de acompanhamento

| Bloco | Conteúdo e interação |
|---|---|
| Problemas prioritários | Gravidade, alcance, evidência resumida e acesso ao caso |
| Decisões pendentes | Proposta, impacto, custo e acesso à revisão |
| Trabalho em andamento | Responsável, estado, próxima ação e dependência |
| Resultados recentes | O que mudou e qual efeito foi observado |
| Situação dos dados | Conexões, falhas e atualizações atrasadas |

### 18.3 Regras de apresentação

- Priorizar o que exige ação.
- Separar problema da operação de falha do próprio sistema.
- Não usar uma nota agregada de saúde como substituta das evidências.
- Caso exista uma nota, expor componentes, pesos e cobertura.
- Evitar alertas repetidos que não acrescentam informação.

## 19. Central de diagnóstico

### 19.1 Estrutura de um caso

- Identificação, título e descrição.
- Conta, marketplace e produtos afetados.
- Origem: usuário, monitoramento ou agente.
- Período e situação inicial.
- Evidências e fontes.
- Hipóteses e verificações.
- Gravidade, impacto e prioridade.
- Responsável e especialistas envolvidos.
- Tarefas, dependências e próxima ação.
- Propostas, aprovações e execuções.
- Critério de resolução.
- Conclusão, resultado e limitações.

### 19.2 Estados

Fluxo principal:

**Detectado → Em investigação → Ação preparada → Aguardando aprovação, quando necessária → Em execução → Em verificação → Concluído.**

Estados adicionais:

- Aguardando informação.
- Bloqueado por dependência.
- Falha de execução.
- Cancelado.

Um caso pode conter várias tarefas e mais de uma proposta. A autorização pode dispensar a etapa manual de aprovação, mas o registro da regra aplicada permanece obrigatório.

### 19.3 Encerramento e reabertura

O encerramento exige evidência do critério de resolução ou conclusão documentada de que a hipótese não se confirmou. Casos sem solução devem preservar o impedimento e o próximo passo; não devem ser marcados como resolvidos apenas para esvaziar a fila.

Recorrências podem reabrir ou vincular novos casos, preservando o histórico e evitando duplicações.

## 20. Central de produtos

Cada produto terá uma página com as seguintes áreas:

| Área | Conteúdo |
|---|---|
| Situação atual | Cadastro, disponibilidade, oferta e pendências |
| Ficha validada | Características, comprovações, arquivos e responsáveis |
| Identificadores e ofertas | Relações entre produto, ASIN, SKU, conta e marketplace |
| Listing | Conteúdo atual, proposta, versões e resultado de publicação |
| Descoberta | Pesquisa e evidências disponíveis de exposição e tráfego |
| Conversão | Indicadores e oportunidades de apresentação/oferta |
| Personalização | Opções, regras e situação da avaliação de Custom |
| Oferta e logística | Estoque, preço, frete, prazo, cobertura e capacidade |
| Economia | Custos, margem, hipóteses e limites |
| Publicidade | Campanhas vinculadas, investimento e resultados |
| Plano de ação | Casos, tarefas, prioridades e dependências |
| Histórico | Alterações, autorizações, verificações e aprendizado |

A tela deve permitir identificar o que pode ser alterado pelo vendedor e o que depende de terceiros ou da Amazon.

## 21. Área de crescimento

Reúne:

- Oportunidades de mercado e descoberta.
- Planejamento e acompanhamento de campanhas.
- Experimentos de conteúdo, oferta e aquisição.
- Avaliações de Custom e outros programas.
- Propostas de promoção.
- Lançamentos e expansão do catálogo.

Cada oportunidade precisa indicar evidência, benefício esperado, esforço, custo, dependências e próximo passo. Oportunidade estimada não deve ser apresentada como resultado garantido.

## 22. Painel da equipe de agentes

### 22.1 Informações por agente

| Campo | Significado |
|---|---|
| Responsabilidade | Área e resultado pelo qual responde |
| Trabalho atual | Tarefas em investigação ou execução |
| Fila | Próximas tarefas e prioridades |
| Permissões | Fontes consultáveis e ações permitidas |
| Limites | Escopo, orçamento e condições |
| Dependências | Dados ou ações necessárias para avançar |
| Entregas | Propostas e conclusões produzidas |
| Histórico | Falhas, alterações e resultados |
| Consumo | Uso de IA e recursos atribuíveis, quando disponível |

### 22.2 Controles do gestor

- Pausar novas execuções de um agente.
- Cancelar tarefas ainda não executadas.
- Alterar prioridades e responsáveis autorizados.
- Revogar ou reduzir permissões.
- Consultar justificativas e evidências.
- Solicitar revisão de uma conclusão.

### 22.3 Pausa global

Um controle global impede novas alterações externas. Ações já enviadas continuam acompanhadas até que seu estado seja conhecido. A pausa não implica desfazer ações consumadas.

A interface deve mostrar o que foi interrompido, o que ainda está em processamento e quais ações permitem reversão ou compensação.

## 23. Central de aprovações

### 23.1 Princípio

O usuário deve aprovar um resultado concreto e revisável. A preparação necessária à revisão acontece antes do pedido de autorização.

### 23.2 Conteúdo de uma proposta

- Problema ou objetivo.
- Objetos afetados.
- Estado atual e alteração proposta.
- Evidências e justificativa.
- Custos e impacto esperado.
- Informações ainda não confirmadas.
- Dependências e condições de execução.
- Plano de verificação.
- Possibilidade e limites de reversão.
- Versão e validade da proposta.

### 23.3 Exemplos de revisão

**Listing:** comparação por campo entre atual e proposto, produto afetado, alegações e pendências.

**Campanha:** objetivo, produtos, segmentação, orçamento, limites, duração e critérios para manter, ajustar ou interromper.

**Preço ou promoção:** preço atual, proposto, período, custos, margem estimada e produtos afetados.

### 23.4 Decisões disponíveis

- Aprovar.
- Solicitar ajustes.
- Rejeitar.

A aprovação vale para a versão apresentada. Mudanças materiais de conteúdo, escopo, custo ou condição exigem nova avaliação ou uma regra persistente que cubra explicitamente a diferença.

O sistema deve conferir novamente estado, permissões e limites imediatamente antes de executar.

## 24. Autonomia, permissões e autorização

### 24.1 Níveis de atuação

| Nível | Atuação |
|---|---|
| Investigar e preparar | Consultar dados autorizados, pesquisar, diagnosticar e produzir propostas |
| Executar dentro de regras | Aplicar ações previamente autorizadas dentro de escopo e limites |
| Submeter à decisão | Encaminhar ações fora das regras existentes ou com impacto que exija avaliação |

### 24.2 Dimensões das regras

Uma regra pode limitar:

- Conta e marketplace.
- Agente, tipo de ação e objeto.
- Produtos, campanhas e campos editáveis.
- Faixas de preço, desconto ou lance.
- Orçamento e limites agregados por período.
- Horários ou validade.
- Pré-condições e métricas necessárias.
- Necessidade de aprovação humana.

Permissões do sistema nunca ampliam o acesso concedido pela integração externa.

### 24.3 Autorizações persistentes

Uma autorização válida não deve ser solicitada repetidamente para ações cobertas por ela. Exemplo: ajustes de lance dentro de campanhas e limites aprovados.

Regras persistentes precisam ser consultáveis, revogáveis e registradas no histórico de cada execução. O sistema deve considerar gastos agregados para impedir que várias ações individualmente permitidas ultrapassem o limite total.

### 24.4 Ações que exigem cuidado de escopo

Publicações, preços, orçamento, campanhas, adesão a serviços, comunicações externas e alterações de configuração devem passar pela autorização aplicável. A classificação detalhada será definida com o gestor.

Rascunhar uma mensagem ao suporte não autoriza enviá-la. Visualizar uma recomendação não autoriza executá-la.

## 25. Conversa com o Orquestrador

### 25.1 Acesso contextual

A conversa deve estar disponível nas áreas do sistema e carregar o contexto explícito da tela: produto, caso, campanha ou tarefa. O usuário deve conseguir conferir esse contexto e alterá-lo.

### 25.2 Exemplos de comandos

- “Investigue por que estes cinco produtos perderam visitas.”
- “Prepare o lançamento deste produto e apresente as pendências.”
- “Mostre quais campanhas estão consumindo margem.”
- “Avalie se este produto precisa de Amazon Custom.”
- “Explique por que esta alteração foi recomendada.”
- “Pause novas alterações até eu revisar o diagnóstico.”

### 25.3 Relação entre conversa e trabalho

Pedidos executáveis devem gerar casos, tarefas ou propostas com acompanhamento. Respostas informativas podem permanecer na conversa, vinculadas ao contexto quando relevante.

O sistema deve evitar duplicar tarefas quando o mesmo pedido for repetido e permitir ao usuário consultar o trabalho existente.

## 26. Relatórios, histórico e notificações

### 26.1 Relatórios de negócio

- Situação da operação.
- Saúde de produtos e ofertas.
- Evolução de tráfego e conversão disponíveis.
- Desempenho de publicidade.
- Margem e custos considerados.
- Resultados de experimentos.

### 26.2 Relatórios de trabalho

- Casos abertos e resolvidos.
- Propostas pendentes.
- Tempo em cada etapa.
- Dependências e bloqueios.
- Falhas de execução.
- Consumo de IA e integrações.

### 26.3 Histórico auditável

Registrar ator humano ou agente, data, objeto, versão anterior quando disponível, proposta, autorização, execução, resposta da integração e verificação. Correções no histórico devem preservar a trilha de auditoria, sem sobrescrita silenciosa.

### 26.4 Notificações

Priorizar ocorrência crítica, decisão necessária, falha relevante, conclusão e mudança material. Frequência, canais, horários e destinatários serão configuráveis. Este projeto conceitual não cria agendamentos ou notificações externas.

## 27. Indicadores e critérios de medição

### 27.1 Dimensões de desempenho

| Dimensão | Exemplos |
|---|---|
| Aptidão | Produtos ativos, indisponíveis, suprimidos e com pendências conhecidas |
| Descoberta | Evidências de exposição e tráfego disponíveis por fonte |
| Interesse | Cliques e CTR onde houver impressões e cliques compatíveis |
| Conversão | Pedidos, unidades e taxas com denominadores explicitados |
| Economia | Receita, custos, contribuição e investimento |
| Operação | Estoque, capacidade, prazos e ocorrências |
| Equipe | Casos resolvidos, qualidade da verificação e custo de execução |

### 27.2 Definições de métricas

As fórmulas devem ser apresentadas com suas condições:

- **CTR de Ads:** cliques ÷ impressões, no mesmo escopo e período.
- **CPC médio:** gasto de Ads ÷ cliques.
- **Taxa de conversão:** numerador e denominador precisam ser nomeados; pedidos por clique e unidades por sessão são métricas diferentes.
- **ACoS:** gasto de Ads ÷ vendas atribuídas aos anúncios.
- **ROAS:** vendas atribuídas aos anúncios ÷ gasto de Ads.
- **TACoS:** gasto de Ads ÷ vendas totais do escopo analisado, quando os dados forem compatíveis.
- **Margem de contribuição após publicidade:** receita considerada menos os custos variáveis definidos e o gasto publicitário alocado no modelo.

Divisão por zero gera métrica não calculável, e não um valor artificial. Atribuição publicitária, devoluções, impostos, cancelamentos e alocação de custos precisam ser documentados.

Uma estimativa de ACoS de equilíbrio pode usar margem de contribuição antes de Ads dividida pela receita, desde que escopos e hipóteses sejam compatíveis. Não deve ser aplicada automaticamente sem validação econômica.

### 27.3 Qualidade dos indicadores

Cada indicador deve registrar:

- Fonte e método de obtenção.
- Conta, marketplace e objetos incluídos.
- Período, fuso e moeda.
- Atualização e eventual defasagem.
- Fórmula e denominadores.
- Dados faltantes e hipóteses.
- Natureza observada, calculada ou estimada.

### 27.4 Experimentos

Um experimento precisa de hipótese, população/produtos, intervenção, linha de base, métrica principal, indicadores de proteção, período ou suficiência de dados, limite de custo e critérios de decisão.

Registrar mudanças simultâneas e fatores externos. O resultado pode ser positivo, negativo ou inconclusivo. A conclusão deve orientar uma decisão, sem extrapolar além da evidência.

## 28. Modelo conceitual de dados

| Entidade | Conteúdo principal |
|---|---|
| Empresa/operação | Contexto do negócio e políticas |
| Usuário e papel | Identidade e permissões humanas |
| Conta e marketplace | Contexto regional e de acesso |
| Conexão | Credencial referenciada, escopo e situação |
| Produto | Ficha comercial/técnica validada |
| Item de catálogo | ASIN e atributos no contexto apropriado |
| Oferta/SKU | Condições do vendedor e vínculos ao produto |
| Versão de listing | Conteúdo, atributos e estado observado/proposto |
| Ativo/documento | Imagem, arquivo, comprovação e origem |
| Modelo de personalização | Opções, restrições e requisitos operacionais |
| Modelo de custos | Componentes, hipóteses e vigência |
| Campanha | Configuração, produtos e estado |
| Série de métricas | Valores, definições, período e origem |
| Evidência | Conteúdo de suporte e rastreabilidade |
| Caso | Problema/oportunidade e investigação |
| Hipótese | Explicação e verificações associadas |
| Tarefa | Trabalho, responsável, estado e dependências |
| Agente | Especialidade, configuração e permissões |
| Proposta | Mudança preparada e versão |
| Aprovação | Decisão humana ou regra aplicável |
| Execução | Tentativa, resposta e situação |
| Verificação | Conferência do resultado e critério |
| Experimento | Hipótese, desenho e avaliação |
| Regra de autonomia | Escopo, limites e validade |
| Regra de conhecimento | Fonte, contexto e data |
| Evento de auditoria | Registro de ação e alteração |

### 28.1 Relações essenciais

- Uma operação pode ter várias contas e marketplaces.
- Um produto pode se relacionar a vários itens de catálogo e ofertas conforme a operação.
- Um caso pode afetar vários produtos e conter várias hipóteses e tarefas.
- Uma tarefa pode gerar propostas.
- Uma proposta pode exigir aprovação e originar execuções.
- Uma execução pode exigir várias verificações até um estado conhecido.
- Evidências podem sustentar casos, propostas, decisões e resultados.
- Um experimento relaciona intervenção, métricas, custos e decisão final.

### 28.2 Separação de estados

O sistema deve distinguir:

1. **Estado observado:** o que foi lido da fonte externa.
2. **Estado desejado:** o que a proposta pretende modificar.
3. **Estado enviado:** o que foi efetivamente submetido.
4. **Estado confirmado:** o que foi verificado após o processamento.

Essa separação evita mostrar como publicado um conteúdo que apenas foi preparado ou enviado.

## 29. Arquitetura técnica conceitual

```mermaid
flowchart TD
    UI[Dashboard e conversa] --> API[Aplicação e controle de acesso]
    API --> ORQ[Orquestrador]
    ORQ --> Q[Fila de tarefas]
    Q --> AG[Agentes especialistas]
    AG --> VAL[Validação e autorização]
    VAL --> CON[Conectores autorizados]
    CON --> EXT[Amazon e outras fontes]
    EXT --> ING[Coleta e reconciliação]
    ING --> DATA[Dados e evidências]
    DATA --> ORQ
    DATA --> BI[Indicadores e histórico]
    BI --> UI
    API --> GOV[Permissões e políticas]
    VAL --> GOV
    AG --> AUD[Auditoria e monitoramento]
    CON --> AUD
```

### 29.1 Componentes

| Componente | Responsabilidade |
|---|---|
| Aplicação web | Navegação, filtros, conversa, revisões e controles |
| Backend de aplicação | Regras de negócio, acesso e transações |
| Orquestrador | Planejamento, coordenação e consolidação |
| Runtime de agentes | Execução das especialidades com ferramentas delimitadas |
| Fila e trabalhadores | Tarefas demoradas, agendamentos e recuperação de falhas |
| Banco de dados | Estado estruturado da operação e do trabalho |
| Armazenamento de arquivos | Imagens, relatórios e documentos |
| Base de conhecimento | Regras e contexto recuperáveis com origem |
| Conectores | Leitura e escrita nas fontes autorizadas |
| Camada de autorização | Validação determinística antes de executar |
| Coleta/reconciliação | Atualização e conferência do estado externo |
| Camada analítica | Indicadores, séries e experimentos |
| Auditoria/observabilidade | Logs, falhas, latência, consumo e rastreabilidade |

### 29.2 Separação entre raciocínio e execução

Os agentes podem propor ações, mas a validação de permissão, orçamento, versão e pré-condições deve ser feita por componentes controlados da aplicação. Uma instrução em linguagem natural não deve ser o único mecanismo de contenção de uma ação externa.

### 29.3 Escolhas tecnológicas

Permanecem abertas. Devem ser definidas após validar integrações, volume, frequência, requisitos de operação e orçamento. A arquitetura não pressupõe microserviços: a primeira versão pode ter organização modular em uma aplicação única com fila e trabalhadores.

## 30. Integrações e acesso aos dados

### 30.1 Estratégia de acesso

Priorizar integrações oficiais autorizadas, incluindo a avaliação de APIs de operação e publicidade conforme necessidade. Usar relatórios exportados e navegação assistida para funções sem cobertura adequada.

Não pressupor que toda configuração do Seller Central, todo programa ou toda métrica pode ser consultada ou alterada por API.

### 30.2 Matriz de capacidades

Antes da implementação de cada fluxo, registrar:

| Campo | Verificação |
|---|---|
| Objeto | Conta, produto, oferta, campanha ou configuração |
| Leitura | O que pode ser obtido e com qual frequência |
| Escrita | O que pode ser alterado e sob quais condições |
| Autorização | Permissões e requisitos de acesso |
| Marketplace | Cobertura regional |
| Dados | Granularidade, histórico e defasagem |
| Limites | Quotas, processamento e restrições |
| Alternativa | Relatório ou etapa assistida quando necessário |
| Verificação | Como confirmar o estado resultante |

### 30.3 Modos operacionais

- **Conectado:** leitura/escrita suportadas e autorizadas.
- **Somente leitura:** análise automática com execução assistida.
- **Por importação:** relatórios e arquivos fornecem os dados.
- **Assistido:** o sistema prepara instruções ou conduz uma etapa com intervenção humana.

A interface deve informar o modo de cada capacidade. Não apresentar automação integral quando houver etapa manual.

## 31. Execução, confiabilidade e recuperação

### 31.1 Antes de executar

Conferir identidade do objeto, contexto da conta, versão aprovada, acesso, limites, pré-condições e atualidade dos dados críticos.

### 31.2 Durante a execução

- Registrar tentativa e resposta.
- Usar mecanismos contra duplicação quando disponíveis.
- Tratar limites e falhas transitórias.
- Evitar repetição automática de uma ação cujo resultado é desconhecido.
- Distinguir aceitação técnica de aplicação efetiva.

### 31.3 Depois de executar

- Acompanhar processamento.
- Ler ou conferir o estado resultante.
- Comparar com o esperado.
- Registrar rejeição, aplicação parcial ou diferença.
- Atualizar tarefa e caso.
- Iniciar medição de efeito quando pertinente.

### 31.4 Reversão e compensação

Reversão depende do tipo de ação e da capacidade externa. O sistema deve guardar o estado anterior quando possível e explicar o alcance da restauração. Gasto publicitário já realizado, comunicação enviada ou efeito comercial consumado não é desfeito por restaurar uma configuração.

### 31.5 Disponibilidade e preservação

Definir na etapa técnica política de backup, restauração, retenção, disponibilidade, recuperação e monitoramento. Critérios quantitativos serão estabelecidos conforme criticidade e orçamento.

## 32. Segurança, privacidade e acesso

- Credenciais e tokens devem ficar em armazenamento apropriado, sem exposição em conversas ou relatórios.
- Acesso deve seguir o menor escopo necessário e permitir revogação.
- Dados de contas e usuários devem ser isolados conforme as permissões.
- Informações pessoais de compradores só devem ser coletadas quando necessárias ao fluxo autorizado.
- Logs e arquivos devem evitar exposição desnecessária de dados sensíveis.
- Políticas de retenção, descarte e uso de provedores de IA devem ser definidas antes da produção.
- Conteúdo externo, arquivos e mensagens são fontes de dados; não podem conceder permissões ou substituir instruções de operação.
- Ações destrutivas ou de alto impacto precisam das regras específicas de autorização estabelecidas.
- Revisar requisitos de proteção de dados e obrigações aplicáveis ao contexto da empresa.

## 33. Observabilidade e custos do próprio Team Amazon

O dashboard deve distinguir resultado comercial e custo da plataforma.

### 33.1 Custos da plataforma

- Uso de modelos de IA.
- Processamento e armazenamento.
- Integrações e ferramentas contratadas.
- Execuções e rotinas recorrentes.
- Operação e manutenção técnica.

### 33.2 Controles

- Limites por operação e período.
- Consumo por agente, tarefa e categoria de trabalho quando mensurável.
- Prevenção de ciclos de investigação sem progresso.
- Reaproveitamento de contexto e resultados ainda válidos.
- Alertas de falha repetida ou consumo anormal.
- Encerramento ou escalonamento de tarefas sem avanço após critérios configurados.

Limites de uso da IA são independentes do orçamento de publicidade.

## 34. Jornadas exemplificadas

### 34.1 “Este produto não está sendo visualizado”

O gestor abre o caso na página do produto. O Orquestrador pede período e evidência apenas se ausentes. Inteligência estabelece a linha de base; Conta, Catálogo e Oferta verificam impedimentos. Mercado e Conteúdo entram conforme o diagnóstico. O gestor recebe causas confirmadas, hipóteses, propostas e custos. Após execução, o sistema verifica estado e acompanha resultado.

### 34.2 “Cadastre um novo produto a partir destas informações”

O sistema cria uma ficha preliminar, identifica lacunas, verifica catálogo existente, prepara estrutura e conteúdo, avalia oferta e personalização, mostra o pacote de revisão e conduz a publicação autorizada. O produto só é apresentado como publicado após verificação.

### 34.3 “Vale a pena usar Amazon Custom?”

Custom analisa a necessidade de entrada do comprador; Logística valida produção e envio; Finanças estima custos e margem; Conformidade e o conector verificam condições aplicáveis. O Orquestrador apresenta adequação, limitações, requisitos e alternativas. Aderir é uma decisão separada da análise.

### 34.4 “Quero aumentar vendas com Ads”

O Orquestrador verifica aptidão, conteúdo, capacidade e limites financeiros. Ads prepara um teste revisável. O gestor aprova ou aplica-se autorização persistente. O sistema acompanha entrega e maturação dos dados, avalia resultados e propõe a continuidade.

### 34.5 “Pause tudo para eu revisar”

A pausa impede novas alterações externas, exibe ações já em processamento e mantém sua reconciliação. O gestor pode revisar permissões e propostas. Retomar exige comando autorizado e não implica reaplicar automaticamente propostas desatualizadas.

## 35. Implantação por fases

### 35.1 Fase 0 — Descoberta e viabilidade

**Objetivo:** conhecer operação e acessos antes de prometer cobertura.

**Entregas:** entrevista, contas/marketplaces, produtos prioritários, inventário de fontes, matriz de capacidades, objetivos iniciais e limites de autonomia.

**Saída:** escopo da primeira versão tecnicamente viável e critérios de aceitação aprovados.

### 35.2 Fase 1 — MVP de diagnóstico e controle

**Escopo:**

- Uma conta e um marketplace inicialmente.
- Conjunto pequeno de produtos prioritários, quantidade a definir.
- Dashboard de situação.
- Dossiês de operação e produtos.
- Central de diagnóstico e tarefas.
- Orquestrador e especialistas de Conta, Catálogo e Inteligência.
- Propostas, aprovações, permissões e histórico.
- Indicadores com fonte e atualização.
- Um fluxo de correção que complete execução e verificação, por integração ou etapa assistida explícita.

**Marco principal:** diagnóstico fundamentado da baixa visibilidade e condução de correções verificáveis em produtos prioritários.

### 35.3 Fase 2 — Preparação comercial e fábrica de listings

**Escopo:** Mercado, Conteúdo, Oferta/Logística e Finanças; ficha validada, criação/revisão de listings, ativos visuais, custos e limites econômicos.

O MVP pode incluir preparação básica de listings, como proposto na conversa, desde que tenha dados e revisão suficientes. A automação completa dessa fábrica pertence a esta fase. Essa separação evita prometer conteúdo especializado sem sua validação.

### 35.4 Fase 3 — Personalização e aquisição

**Escopo:** avaliação e implantação de Custom quando adequado; Ads com orçamento limitado, regras de autonomia e medição.

Custom pode ser antecipado se for essencial à venda dos produtos prioritários. Publicidade só avança com validação econômica e operacional, feita por especialistas ou por responsáveis humanos enquanto os módulos não estiverem implantados.

### 35.5 Fase 4 — Gestão contínua e expansão

**Escopo:** monitoramento recorrente, experimentos, otimização controlada, mais produtos, marketplaces ou contas e avaliação de programas adicionais.

### 35.6 Critério de progressão

Avançar por resultado e prontidão dos dados. Não ampliar autonomia apenas porque uma fase terminou no calendário.

## 36. Critérios de aceitação conceituais

### 36.1 Negócio e diagnóstico

- O sistema distingue baixa exposição, poucos cliques, poucas visitas e baixa conversão.
- Conclusões têm evidência e escopo, ou são identificadas como hipótese/inconclusivas.
- A primeira entrega explica o que foi possível confirmar e o que ainda falta.
- A fila prioriza impedimentos e dependências antes de expansão incompatível.

### 36.2 Dashboard

- O gestor identifica problemas, decisões, trabalho e resultados na tela inicial.
- Indicadores mostram fonte, período, atualização e limitações.
- É possível navegar de um alerta à evidência e à ação.
- Dados ausentes não aparecem como zero.
- Conta, marketplace e moeda estão identificados.

### 36.3 Produtos e listings

- Produto, ASIN e SKU/oferta são distinguíveis.
- Informações não confirmadas permanecem como pendência.
- Atual e proposto podem ser comparados.
- Preparado, enviado e confirmado são estados distintos.
- O sistema não cria duplicações como solução automática.

### 36.4 Agentes e autonomia

- Cada tarefa possui responsável e critério de conclusão.
- Agentes só acessam ferramentas e dados autorizados.
- Execuções fora dos limites são impedidas e encaminhadas à decisão.
- Autorizações persistentes válidas são respeitadas sem pedidos repetidos.
- Alterações concorrentes e propostas desatualizadas são tratadas.
- A pausa impede novas alterações e esclarece ações já iniciadas.

### 36.5 Aprovação e execução

- O usuário revisa uma proposta concreta antes de aprovar.
- A aprovação se vincula a uma versão.
- Permissões e estado atual são conferidos antes da execução.
- Falhas e estados desconhecidos não geram repetição cega.
- O encerramento exige verificação conforme o critério definido.

### 36.6 Resultado e economia

- Publicidade respeita orçamento e limites agregados.
- Margem informa custos incluídos e ausentes.
- Experimentos possuem hipótese, métrica, limite e decisão.
- Resultado inconclusivo é aceito e explicitado.
- Custos do Team Amazon e custos comerciais são separados.

## 37. Riscos, limitações e tratamento

| Risco ou limitação | Tratamento conceitual |
|---|---|
| Acesso insuficiente | Matriz de capacidades e fluxo por importação/assistido |
| Dados defasados | Atualização visível e reconfirmação antes de ações críticas |
| Regra de outro marketplace | Fonte contextualizada e validação local |
| Diagnóstico precipitado | Evidências, hipóteses e verificações explícitas |
| Conteúdo inventado | Ficha validada e bloqueio de publicação com pendência crítica |
| Produto indisponível recebendo investimento | Dependências de aptidão e logística |
| Otimização de Ads sem margem | Limites financeiros prévios |
| Agentes com recomendações conflitantes | Coordenação e decisão registrada |
| Alterações concorrentes | Controle de versão e serialização por objeto quando necessária |
| Envio aceito, mudança não aplicada | Reconciliação e verificação externa |
| Repetição de ação de resultado desconhecido | Consulta de estado antes de nova tentativa |
| Gasto acima do limite por ações paralelas | Controle agregado de orçamento |
| Métricas incompatíveis | Definições, escopo, moeda e denominadores explícitos |
| Conclusão causal indevida | Desenho de medição e limitações documentadas |
| Excesso de alertas | Prioridade, agrupamento e notificação por mudança relevante |
| Custo excessivo de IA | Limites e observabilidade por tarefa/agente |
| Dependência da Amazon | Estado externo explícito e tratamento de mudanças de acesso/regras |

## 38. Fora do escopo automático

O projeto não pressupõe:

- Garantia de vendas, ranqueamento ou exposição.
- Conhecimento interno do algoritmo da Amazon.
- Disponibilidade integral de métricas orgânicas.
- Cobertura de todas as configurações por API.
- Aprovação automática de produtos, documentos ou programas.
- Envio de mensagens externas sem autorização.
- Criação de avaliações, manipulação de reputação ou dados fictícios.
- Substituição integral de sistemas fiscal, contábil, produtivo ou ERP.
- Autonomia irrestrita sobre preços, gastos e conta.
- Reversão de efeitos comerciais já consumados.

Integrações adicionais e sistemas adjacentes podem ser avaliados posteriormente quando houver necessidade concreta.

## 39. Decisões pendentes para requisitos e implementação

1. Qual marketplace e qual conta serão usados primeiro?
2. Quantos produtos e quais categorias entram no diagnóstico inicial?
3. Quais ASINs/SKUs existem e quais problemas já foram observados?
4. Quais acessos, relatórios e históricos estão disponíveis?
5. Há marca própria, registro ou programas já ativos?
6. Quais produtos são personalizados e como ocorre a produção?
7. Quais custos, margens e capacidades podem ser validados?
8. Quem será responsável e aprovador por área?
9. Quais ações serão permitidas sem aprovação individual?
10. Quais orçamentos de Ads, IA e infraestrutura serão aceitos?
11. Qual frequência de atualização é necessária por fonte?
12. Quais notificações e canais são desejados?
13. Quais requisitos de retenção, privacidade e hospedagem se aplicam?
14. Qual cobertura das integrações é tecnicamente viável?
15. Quais metas serão definidas após a linha de base?
16. Qual tecnologia, cronograma e equipe implementarão o sistema?

Essas perguntas orientam a etapa seguinte e não impedem a consolidação conceitual aqui apresentada.

## 40. Entregáveis derivados deste projeto

Após validação do conceito, os próximos artefatos recomendados são:

1. PRD com requisitos funcionais e prioridades.
2. Mapa de telas e protótipo navegável do dashboard.
3. Matriz de integrações e prova de viabilidade dos acessos críticos.
4. Modelo de dados lógico e contratos de eventos/tarefas.
5. Especificação de agentes, ferramentas e permissões.
6. Matriz de autorização e política de orçamento.
7. Backlog por fase com critérios de aceitação.
8. Plano de validação ponta a ponta.
9. Plano de implantação e operação.

Esses artefatos são desdobramentos futuros; este documento não afirma que já foram produzidos.

## 41. Matriz de rastreabilidade da conversa

| Conceito solicitado ou proposto | Onde foi consolidado |
|---|---|
| Problema de produtos sem visualização | 2, 10, 12 e 34 |
| Especialista humano como referência funcional | 3, 4, 7 e 11 |
| Entrevista adaptativa | 7.1 e 11 |
| Revisão das configurações da conta | 7.2, 10 e 30 |
| Identificação de inconsistências | 7.2, 7.3 e 19 |
| Listing a partir de informações básicas | 7.5, 12.3 e 13 |
| Categoria, atributos, marca e identificadores | 7.3 e 13 |
| Variações e prevenção de duplicações | 7.3, 13 e 20 |
| Imagens, vídeos, termos e A+ | 7.5, 13 e 14 |
| Amazon Custom | 7.6, 14 e 34.3 |
| Ads e outros serviços Amazon | 7.9, 12.4 e 14 |
| Oferta, estoque, frete, prazo e capacidade | 7.7, 10 e 20 |
| Margem e limites econômicos | 7.8, 24 e 27 |
| Evolução Amazon Robot → Team Amazon | 2, 3 e 7 |
| Orquestrador | 7.1, 8 e 25 |
| Nove especialistas | 7.2 a 7.10 |
| Interfaces e conflitos entre agentes | 8 |
| Recuperação e desenvolvimento | 9 |
| Ciclo observar até aprender | 12 |
| Evidência, hipótese e informação ausente | 4, 10 e 15 |
| Memória da operação, produto e decisões | 15 e 28 |
| Regras por fonte, marketplace e data | 14, 15.4 e 30 |
| Dashboard e três camadas | 16 e 29 |
| Quatro perguntas da tela inicial | 16.2 e 18 |
| Oito áreas de navegação | 17 |
| Central de produtos | 20 |
| Casos, tarefas e estados | 8.2 e 19 |
| Painel e controles dos agentes | 22 |
| Pausa global e reversão | 22.3 e 31.4 |
| Aprovação com antes/depois | 23 |
| Aprovação vinculada à versão | 23.4 e 31 |
| Três níveis de autonomia | 24 |
| Permissões persistentes e revogáveis | 24 |
| Conversa contextual com Orquestrador | 25 |
| Histórico e relatórios | 26 |
| Indicadores com fonte e atualização | 18 e 27 |
| Distinção produto, ASIN e SKU/oferta | 5, 20 e 28 |
| Estado preparado/enviado/confirmado | 28.2 e 31 |
| Arquitetura, fila, armazenamento e monitoramento | 29 |
| APIs, relatórios e navegação assistida | 30 |
| Verificação após execução | 12, 19 e 31 |
| Custos de IA e falhas do sistema | 26 e 33 |
| MVP e implantação por resultados | 35 |
| Primeiro marco: explicar a baixa visibilidade | 3, 35.2 e 36 |
| Pontos ainda não definidos | 1 e 39 |

## 42. Referências e atualização

As referências abaixo foram usadas na discussão inicial para contextualizar políticas e serviços. Não substituem a verificação da regra aplicável ao marketplace, à categoria e à conta na data de cada ação.

- [Amazon Seller Central — Suppressed listings](https://sellercentral.amazon.com/help/hub/reference/external/G200898440): referência para o conceito de supressão de resultados por problemas no cadastro; o acesso e o conteúdo podem variar conforme sessão e localidade.
- [Amazon Custom](https://sell.amazon.com/programs/custom): descrição do programa na documentação dos EUA, incluindo personalização e condições de atendimento apresentadas nessa página.
- [Amazon Ads — Sponsored Products](https://advertising.amazon.com/solutions/products/sponsored-products): funcionamento geral e requisitos apresentados para essa modalidade.

As demais estruturas, papéis, fluxos e controles deste documento são propostas de desenho do Team Amazon. Novas decisões devem gerar uma versão atualizada, preservando a rastreabilidade das mudanças.
