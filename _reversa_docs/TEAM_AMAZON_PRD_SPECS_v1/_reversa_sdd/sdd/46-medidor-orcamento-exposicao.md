# SPEC-46 — Elemento — Medidor de orçamento e exposição

**Status:** 🟡 PLANEJADO — especificação para implementação futura.  
**Versão:** 1.0 · **Data:** 8 de dezembro de 2026.  
**Fonte:** [Projeto Conceitual](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md), seções 7.8, 24, 27 e 33.  
**Dependências de capacidade:** SPEC-07 e SPEC-09; fontes econômicas e publicitárias são entradas opcionais por estágio.  
**Responsável de produto:** gestor da operação; responsável técnico a designar.

**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas.

## Objetivo e resultado esperado

Tornar visíveis limite autorizado, gasto conhecido e exposição ainda incerta, sem transformar reserva em garantia de teto externo. O elemento apresenta o modelo econômico e a política de orçamento, sem recalcular autorização no navegador.

## Escopo e limites

Indicador, detalhamento do envelope, frescor e encaminhamento de decisão. Fora: produzir custos, gerir campanhas ou prometer teto absoluto quando a fonte não o garante.

Contratos internos propostos para implementação futura; nenhuma integração foi executada. Limites e parâmetros dependem de validação.

## Elementos e requisitos funcionais

| Elemento | Nome | Comportamento |
|---|---|---|
| E-46-01 | Resumo do envelope | Mostra teto operacional, período, moeda, gasto observado, reserva e margem conservadora sem dupla contagem. |
| E-46-02 | Detalhamento de exposição | Separa valores conhecidos/estimados, composição, limites nativos verificados e tolerância operacional. |
| E-46-03 | Alerta e encaminhamento | Informa perda de visibilidade, aumento bloqueado e contenção autorizada; abre proposta, sem executar livremente. |

- **RF-46-01:** Valores estimados usam rótulo explícito e não viram gasto apurado.
- **RF-46-02:** Envelopes IA e Ads não são somados nem intercambiados.
- **RF-46-03:** Moedas e períodos incompatíveis impedem consolidação silenciosa.
- **RF-46-04:** F04 usa exemplos sintéticos e ledger; economia real só após capacidade correspondente em F08, Ads contínuo em F12.

## Contratos, entidades e estados

Props: envelope_snapshot, scope, currency, period, quality, capabilities. Snapshot contém limit, observed_spend, pending_estimate, reservations, safety_margin, available_exposure, calculated_at e policy_revision. QueryBudgetEnvelope retorna composição e fórmula canônica do servidor. Eventos: breakdown_opened, policy_requested e containment_requested. A composição deve evitar contar a mesma exposição como reserva e estimativa simultaneamente.

Comandos carregam contexto e revisão; o servidor revalida acesso e estado. Eventos identificam objeto, ator e correlação.

## Erros e requisitos não funcionais

STALE_SPEND identifica último dado e contenção aplicável. EXPOSURE_UNKNOWN não mostra saldo seguro. CURRENCY_MISMATCH impede soma. POLICY_CHANGED exige recarregar, sem alterar política pelo elemento.

Barra possui alternativa textual com números e situação; cor não é única informação. Fórmula acessível no detalhamento. Atualização não modifica foco. Um percentual além de cem deve aparecer numericamente, sem truncar e ocultar excesso.

## Stories e alocação de sprint

Pontos são preliminares. Ordenar dependências dentro da sprint; consumo em página não cria dependência inversa do elemento.

### US-46-01 — Mostrar envelope e composição básica

**Sprint:** S08
**Etapa:** F04
**Prioridade:** P0  
**Pontos:** 3  
**Dependências:** Nenhuma.

Como gestor, quero distinguir limite, gasto e reserva para compreender a verba comprometida.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado ledger sintético consistente, quando renderizar, então exibe composição e saldo definido pelo servidor.
- **Dado/Quando/Então — falha ou limite:** Dados envelopes de moedas diferentes, quando consolidar, então recusa soma e explica incompatibilidade.

**Tarefas técnicas:** Criar indicador e detalhamento; mapear contrato; usar dados sintéticos explicitamente.

**Evidência de entrega:** Exemplos de saldo, excesso e moeda incompatível sem campanha real.

### US-46-02 — Expor incerteza e mudança de política

**Sprint:** S08
**Etapa:** F04
**Prioridade:** P0  
**Pontos:** 3  
**Dependências:** US-46-01.

Como financeiro, quero ver exposição incerta para evitar interpretar um saldo artificial.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dada reserva pendente, quando abrir detalhe, então distingue gasto e reserva sem dupla contagem.
- **Dado/Quando/Então — falha ou limite:** Dado gasto desconhecido ou política alterada, quando atualizar, então não mostra saldo garantido e solicita releitura.

**Tarefas técnicas:** Tratar qualidade e revisão; mostrar fórmula e reason_code.

**Evidência de entrega:** Cenário concorrente e estado desconhecido com explicação acessível.

### US-46-03 — Consumir limites econômicos validados

**Sprint:** S16
**Etapa:** F08
**Prioridade:** P1  
**Pontos:** 3  
**Dependências:** US-46-02.

Como gestor, quero relacionar limite e margem validada para revisar investimento.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dado modelo financeiro publicado com vigência, quando anexar referência, então mostra origem e custos considerados.
- **Dado/Quando/Então — falha ou limite:** Dado modelo incompleto, quando exibir, então marca estimativa e não libera investimento por decisão local.

**Tarefas técnicas:** Integrar entrada versionada do domínio financeiro; mostrar validade e lacunas.

**Evidência de entrega:** Modelo válido e modelo estimado sem autorização implícita.

### US-46-04 — Acompanhar exposição contínua de Ads

**Sprint:** S20
**Etapa:** F12
**Prioridade:** P1  
**Pontos:** 5  
**Dependências:** US-46-03.

Como gestor, quero acompanhar gasto defasado para aplicar contenção conforme política aprovada.

**Critérios de aceite:**

- **Dado/Quando/Então — sucesso:** Dada campanha ativa, quando atualizar envelope, então mostra gasto, exposição pendente e última leitura.
- **Dado/Quando/Então — falha ou limite:** Dado atraso além da tolerância, quando renderizar, então informa aumento bloqueado e contenção autorizada sem garantir teto absoluto.

**Tarefas técnicas:** Consumir ContinuousBudgetPolicy; mostrar frescor/risco residual; encaminhar contenção ao fluxo autorizado.

**Evidência de entrega:** Campanha simulada com atraso e situação de teto nativo não garantido.

## Validação e Definition of Done

- Demonstrar sucesso e falha de cada story com dados de teste identificados.
- Conferir isolamento, permissões e ausência de exposição indevida nos contratos afetados.
- Verificar requisitos funcionais e vincular evidências às stories.
- Documentar configuração, limites, erros e dependências ainda não habilitadas.
- Não substituir pendência externa por dado fictício ou declaração de sucesso.
- Aceitar cada incremento somente após seus critérios; stories de releases futuras permanecem planejadas.
