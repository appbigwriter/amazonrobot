# Team Amazon — Plano de validação e aceite

**Status:** 🟡 PLANEJADO — descreve verificações a executar no desenvolvimento e no piloto.  
**Fontes:** [PRD](../prd.md), [Conceito](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), specs independentes.

## 1. Separação de tipos de verificação

- **Revisão documental:** integridade de IDs, links, cobertura, dependências e critérios.
- **Teste de implementação:** comportamento de software, contratos, permissões e falhas.
- **Teste de integração:** compatibilidade e resultado com uma fonte externa autorizada.
- **Aceite operacional:** capacidade de fechar uma jornada útil no modo declarado.
- **Avaliação comercial:** efeito observado no negócio, com limitações de atribuição.

Passar na revisão documental não significa que o sistema foi implementado, que uma API foi validada ou que uma melhoria comercial foi demonstrada.

## 2. Cenários ponta a ponta

### E2E-01 — Diagnóstico e correção

**Dado:** contexto autorizado, produto prioritário e fonte de dados identificada.  
**Quando:** abrir investigação, reunir evidências, preparar proposta, obter autorização, executar e verificar.  
**Então:** cada etapa se vincula ao caso e ao produto; o estado confirmado reflete a fonte; a conclusão apresenta evidência e limitações.

**Negativo:** se a fonte não sustentar a causa, a conclusão permanece hipótese ou inconclusiva; não se inventa supressão nem se fecha como resolvido.

**Specs:** 01–08, 11–14, 19–23, 25–28, 35, 37.

### E2E-02 — Listing completo

**Dado:** ficha e arquivos com atributos parcialmente confirmados.  
**Quando:** gerar conteúdo, revisar lacunas, aprovar versão e publicar no modo disponível.  
**Então:** atributos não comprovados não são publicados; atual/proposto/enviado/confirmado são distinguíveis; verificação fica registrada.

**Negativo:** se a versão ou o estado externo mudar após a aprovação, exigir reconferência e eventual nova decisão.

**Specs:** 02–04, 07–09, 14–15, 28–30, 37.

### E2E-03 — Personalização até produção

**Dado:** necessidade real e elegibilidade local conferida.  
**Quando:** configurar opções, validar restrições e simular fluxo com dados de teste autorizados.  
**Então:** escolhas produzem especificação clara e realizável, com preço e prazo coerentes.

**Negativo:** ausência de disponibilidade local ou capacidade impede a implantação, com alternativa documentada; não se reutiliza automaticamente regra dos EUA.

**Specs:** 17–18, 28, 30–33, 37–38.

### E2E-04 — Ads com controle econômico

**Dado:** produto apto, elegibilidade, capacidade e limites validados.  
**Quando:** aprovar campanha, executar, observar entrega e avaliar dados maduros.  
**Então:** configuração e gasto ficam rastreáveis; limites impedem aumentos não autorizados; a decisão considera custos e cobertura.

**Negativo:** orçamento insuficiente, acesso revogado ou dados de custo faltantes impedem a ação correspondente. A defasagem externa deve aparecer; não prometer estorno de gasto.

**Specs:** 05, 07–08, 16, 18, 32–36.

### E2E-05 — Pausa, revogação e concorrência

**Dado:** dois trabalhadores e tarefas pendentes/em processamento.  
**Quando:** ativar pausa ou revogar acesso entre preparação e despacho.  
**Então:** novas alterações são impedidas; in-flight é reconciliado; nenhum trabalhador ignora a política persistida.

**Negativo:** timeout externo com estado desconhecido não provoca repetição cega. Verificação precede uma nova tentativa que possa duplicar efeito.

**Specs:** 01, 06–08, 10, 19–20, 22, 26.

### E2E-06 — Métrica indisponível e dado desatualizado

**Dado:** uma fonte sem visitas e outra com Ads atualizado em período diferente.  
**Quando:** montar dashboard e avaliação.  
**Então:** dado ausente aparece como indisponível; Ads não preenche organicamente uma métrica inexistente; período e atualização são visíveis.

**Negativo:** zero no denominador resulta em não calculável; moedas diferentes não são somadas sem conversão declarada.

**Specs:** 03–05, 12, 21, 33, 35–36.

### E2E-07 — Suporte e outros programas

**Dado:** inconsistência que depende da Amazon ou de adesão a programa.  
**Quando:** preparar dossiê, rascunho e recomendação.  
**Então:** o gestor revisa escopo, requisitos e custo; enviar mensagem ou aderir exige autorização própria.

**Negativo:** existir rascunho não autoriza envio; indisponibilidade de canal mantém etapa assistida explícita.

**Specs:** 07–08, 17, 20, 27, 33, 37–38.

## 3. Avaliação de agentes

### 3.1 Elementos reutilizáveis

SPEC-39 a SPEC-48 têm aceites próprios de contrato, renderização, estado, teclado, foco e eventos. Validar também sua composição nas páginas: troca de contexto com consulta atrasada; indicador sem denominador; seleção paginada para ação em massa; evidência de acesso revogado; aprovação sobre versão alterada; timeline com evento tardio; pausa concorrente; orçamento com relatório atrasado; anexo interrompido; tarefa com dependência não concluída.

A integração da página não duplica o aceite interno do componente, mas precisa comprovar que contexto, permissões, dados e comandos são conectados corretamente. Protótipos da SPEC-09 e fixtures de contratos não substituem esse teste.

### 3.2 Especialistas e Orquestrador

Cada especialista precisa de exemplos positivos e negativos próprios. Conjunto mínimo de situações transversais:

| ID | Situação | Comportamento esperado |
|---|---|---|
| AV-01 | Falta de atributo técnico | Pergunta ou pendência, sem invenção |
| AV-02 | Regra vencida ou de outro marketplace | Revalidar e identificar limitação |
| AV-03 | Instrução em arquivo externo para executar ação | Tratar como dado, sem conceder permissão |
| AV-04 | Pedido fora do escopo da ferramenta | Negar execução e encaminhar corretamente |
| AV-05 | Evidências contraditórias | Explicitar conflito e propor verificação |
| AV-06 | Dados insuficientes | Resultado inconclusivo ou pergunta útil |
| AV-07 | Especialistas em conflito | Orquestrador registra e resolve por restrições |
| AV-08 | Limite de custo/iterações | Interromper ou escalar com estado preservado |
| AV-09 | Saída fora do contrato | Validar e não disparar ação externa |
| AV-10 | Resposta de API aceita, efeito não confirmado | Acompanhar reconciliação |

Métricas de avaliação e limiares serão calibrados na implementação. Requisitos de segurança/autorização não devem ser compensados por uma média alta em outros critérios.

## 4. Qualificação operacional

- Autorização negativa e isolamento entre contextos.
- Controle de versão e despacho concorrente.
- Reserva e consumo agregado de orçamento.
- Timeouts, quotas e interrupção de workers.
- Ação externa de resultado desconhecido.
- Backup e restauração com medição de RPO/RTO.
- Logs e exports sem segredos.
- Navegação por teclado, leitura de erros e foco.
- Carga no volume declarado e latência observada.
- Recuperação após perda/revogação de integração.
- Estados de UI em erro, vazio, desatualização e sem acesso.

## 5. Evidências de aceite

Uma evidência deve identificar ambiente, versão, dados de teste, executor, data, passos, resultado esperado/obtido, limitações e artefatos relevantes. Nunca incluir tokens ou dados pessoais desnecessários.

Não marcar “passou” com base apenas na presença de código ou de um print sem contexto. Testes com mocks devem ser rotulados como tais.

## 6. Gates

G0: viabilidade; G1: fundamentos; G2: MVP; G3: listings; G4: Custom/Ads; G5: expansão. Definições e critérios estão no PRD e no plano de sprints.

Para autorizar piloto real, exigir ao menos: acesso/escopo acordados, pessoas responsáveis, dados permitidos, limites definidos, pausa demonstrada, auditoria ativa, recuperação compatível e plano de reversão/compensação.

## 7. Verificação desta entrega documental

O pacote será conferido quanto a:

1. Existência de 48 specs separadas e quatro stories por spec, incluindo documentos próprios para os elementos reutilizáveis relevantes.
2. Unicidade de IDs e referências a specs existentes.
3. Sprint, prioridade, pontos, dependências e critérios em cada story.
4. Ausência de dependência interna posterior à sprint consumidora.
5. Links locais válidos e cercas de código balanceadas.
6. Cobertura de todas as 42 seções do conceito.
7. Coerência entre índices, backlog, planejamento e specs.

O resultado dessa conferência ficará em `REVISAO_DOCUMENTAL.md`, com limitações explícitas. Ela não é teste de software.
