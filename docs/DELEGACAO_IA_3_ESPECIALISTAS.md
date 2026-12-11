# Briefing de delegação — IA 3

## Objetivo

Implementar e fortalecer os agentes especialistas de domínio do Team Amazon em modo local, determinístico e seguro, sem executar operações externas. Esta frente deve complementar a IA de UI e não alterar os componentes visuais que já estão sendo trabalhados.

## Stories autorizadas

### SPEC-27 — Saúde da conta e avisos

- **US-27-01** — Inventariar avisos e cobertura da conta
- **US-27-02** — Relacionar regras e documentação
- **US-27-03** — Preparar correção e escalonamento
- **US-27-04** — Verificar resolução e recorrência

### SPEC-28 — Identidade e qualidade de catálogo

- **US-28-01** — Mapear identidades e estados
- **US-28-02** — Validar atributos e restrições estruturais
- **US-28-03** — Escolher caminho de catálogo e variações
- **US-28-04** — Preparar correção e conferir resultado

### SPEC-29 — Mercado e oportunidades

- **US-29-01** — Construir mapa de intenções
- **US-29-02** — Comparar alternativas de mercado
- **US-29-03** — Priorizar oportunidades
- **US-29-04** — Entregar briefing e avaliar uso

### SPEC-30 — Conteúdo e materiais de listing

- **US-30-01** — Conferir ficha e alegações
- **US-30-02** — Compor conteúdo por marketplace
- **US-30-03** — Preparar materiais visuais e de marca
- **US-30-04** — Versionar e entregar pacote revisável

Total: **16 stories**.

## Recomendações de execução

1. Trabalhar em branch própria: `codex/specialists-domain`.
2. Ler as specs correspondentes em `_reversa_sdd/sdd/` e as pendências atuais em `_reversa_sdd/implementation/STORY_STATUS.md`.
3. Priorizar contratos tipados, validação de entradas, estados de incerteza, evidências e propostas revisáveis.
4. Reutilizar `app/agents/specialists.py`, módulos de domínio existentes e padrões atuais de `AgentResult`/`Finding`/`Proposal`.
5. Manter cada recomendação vinculada às fontes fornecidas pelo contexto.
6. Separar claramente fato observado, hipótese, recomendação, dado ausente e ação que exigiria autorização.
7. Implementar primeiro o caminho local e determinístico; integrações externas ficam explicitamente pendentes.

## Limites obrigatórios

- Não ler, copiar, alterar ou exibir valores de `.env`.
- Não fazer chamadas para Amazon SP-API, Amazon Ads, Amazon Custom ou canais de suporte.
- Não publicar listings, alterar atributos Amazon, enviar mensagens ou modificar campanhas.
- Não assumir elegibilidade, direitos de contribuição, volume de mercado, tráfego, vendas, custo ou política sem fonte.
- Não converter recomendação em execução ou aprovação.
- Não alterar migrations, RLS, contratos públicos de API ou gates de autorização.
- Não alterar componentes de UI da frente delegada à primeira IA.
- Usar fixtures explicitamente rotuladas como `fixture`, `assisted` ou `observed`.
- Preservar `waiting_data`, `blocked`, `partial` e `external_mutation: not_executed`.

## Critérios técnicos comuns

- Entrada incompleta retorna `waiting_data` com `missing_data` objetivo.
- Dados conflitantes produzem hipóteses/conflitos explícitos, sem escolha silenciosa.
- Cada finding informa classificação, severidade quando aplicável e referências de fonte.
- Toda proposta informa `authorization_required: true` quando implicar mudança.
- Nenhuma resposta inventa métricas, elegibilidade, custos ou resultados comerciais.
- Escopo de conta, marketplace e produto é preservado em todas as saídas.
- Saídas inválidas ou sem identidade suficiente falham de modo estruturado.
- Testes cobrem caminho positivo, ausência de dados, conflito, isolamento e proposta sem mutação.

## Processo por story

1. Mapear o critério de aceite e a pendência existente.
2. Identificar o agente e contrato já existentes.
3. Implementar a menor mudança compatível.
4. Criar/atualizar testes unitários e de contrato.
5. Executar testes direcionados e a suíte de agentes.
6. Atualizar a evidência no arquivo de auditoria apropriado.
7. Manter status `partial` quando depender de fonte externa, credencial, elegibilidade Amazon ou validação humana.
8. Fazer commits pequenos por SPEC ou grupo funcional.

## Entrega obrigatória

Entregar ao orquestrador principal:

- lista de stories implementadas;
- arquivos alterados;
- testes executados e resultados;
- fixtures e fontes utilizadas;
- evidências adicionadas ao ledger;
- dependências externas ainda pendentes;
- riscos ou conflitos encontrados;
- hashes dos commits;
- instruções para reproduzir a validação.

Não fazer merge direto em `master`.

## Fora do escopo

Integrações Amazon reais, suporte Amazon, publicação, Pricing, Ads, Custom, logística externa, execução remota de agentes, alteração financeira, envio de mensagens, geração de tráfego e qualquer mutação fora do ambiente local.
