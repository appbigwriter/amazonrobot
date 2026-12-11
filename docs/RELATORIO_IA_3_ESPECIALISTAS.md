# Relatório de implementação: IA 3, especialistas de domínio (SPEC-27 a 30)

- **Briefing:** `docs/DELEGACAO_IA_3_ESPECIALISTAS.md`
- **Branch:** `codex/specialists-domain` (PR: https://github.com/appbigwriter/amazonrobot/pull/1)
- **Commits:** `7613c0a`, `27eec51`
- **Data:** 2026-12-10

As 16 stories foram implementadas em modo local e determinístico. Todas continuam `partial` no ledger, porque o aceite ainda depende de fonte real da Amazon e de revisão humana.

## Regras comuns aos quatro agentes

- Todo resultado traz o escopo autorizado (`account_id`, `marketplace_id`, `product_ids`), `external_mutation: not_executed` e `contract_version: domain-specialists/1`.
- Toda proposta sai com `authorization_required: true`.
- O bloco `metadata.statements` separa fato observado, hipótese, recomendação, dado ausente e ação que exige autorização.
- Payload ou escopo malformado falha de forma estruturada (`invalid_payload`, `invalid_scope`).
- Escopo sem conta ou sem marketplace volta como `waiting_data`.
- Produto ou marketplace fora do escopo falha com `product_scope_mismatch` ou `marketplace_scope_mismatch`.
- Registros de outra conta ou de outro marketplace são descartados, e os dados deles não aparecem na saída.
- Cada registro informa a procedência (`fixture`, `assisted`, `observed`). O que vier sem rótulo aparece nas limitações como `unlabeled`.
- Nenhuma chamada a SP-API, Ads, Custom ou suporte. Nenhuma leitura de `.env`.

## SPEC-27: saúde da conta (`AccountHealthAgent`)

| Story | Entrega |
|---|---|
| US-27-01 | Inventário com origem, data, escopo, texto original e procedência. A cobertura é `observed`, `partial` ou `unavailable`, e o campo `health_claim` vale sempre `not_asserted`: a falta de acesso nunca vira conta saudável. |
| US-27-02 | Matriz aviso/regra/documento com a fonte de cada exigência. Regra de outro marketplace fica `to_validate`. Regras aplicáveis em conflito viram pendência e bloqueiam a publicação afetada. |
| US-27-03 | Plano ordenado por gravidade, com responsável, documentos, critério de resolução e encaminhamento. Pedido de envio ao suporte gera só rascunho `not_sent`, inclusive quando já existe autorização. |
| US-27-04 | A resolução só vale com leitura posterior que tenha fonte e data. Aviso que some da leitura fica "em verificação". Submissão sem resposta fica `awaiting_dependency`. A recorrência é contada pelo histórico, que nunca é apagado. |

## SPEC-28: catálogo (`CatalogAgent`)

| Story | Entrega |
|---|---|
| US-28-01 | Chave composta por conta, marketplace e SKU. Ofertas com seus estados ficam separadas. SKU igual em outra conta não é unido. SKU apontando para dois ASINs bloqueia mutação. |
| US-28-02 | Relatório por campo (`divergent`, `unavailable`, `invalid_type`, `consistent`) com a fonte da ficha e a do requisito. Requisito de outro marketplace não é aplicado, e a cobertura parcial é declarada. |
| US-28-03 | Correspondência comprovada leva a `existing_offer`. Caminho pedido sem evidência é recusado. Sem checagem de existência, o resultado é `needs_review`. Família de variação sem regra validada fica pendente. |
| US-28-04 | Diff por campo com origem, `base_version` e editabilidade. Campos de texto vão para Conteúdo. Base desatualizada bloqueia. Sem readback, nada conta como confirmado. Rejeições são guardadas com dados sensíveis removidos. |

## SPEC-29: mercado (`MarketAgent`)

| Story | Entrega |
|---|---|
| US-29-01 | Mapa de intenções que liga necessidade, atributo comprovado, fonte e tipo de consulta (marca ou genérica). Termo incompatível é excluído com justificativa. Termos duplicados são unificados, mas necessidades diferentes ficam separadas. |
| US-29-02 | Comparação de preço, frete, personalização, moeda e data. Sem frete ou com moedas diferentes, não há conclusão. Observações conflitantes são preservadas. Dados de outro marketplace não são extrapolados. Amostra pequena é sinalizada. |
| US-29-03 | Fila priorizada com benefício, dependências e próximo responsável. Volume sem fonte não entra na pontuação. Uma busca isolada não vira diagnóstico de desindexação. |
| US-29-04 | Briefing com versão determinística. Fonte vencida exige revalidação. O feedback de uso é registrado. |

## SPEC-30: conteúdo (`ContentAgent`)

| Story | Entrega |
|---|---|
| US-30-01 | Checklist de alegações com fonte. Valor conflitante deixa o campo pendente. Certificação sem prova vira pergunta e não entra no título. |
| US-30-02 | Composição a partir da ficha e das alegações comprovadas. Limites só vêm de regras consultadas. Sem regra, a validação fica parcial. |
| US-30-03 | Roteiro visual ordenado, com objetivo e estágio de cada peça. Ativo sem direito de uso ou com opção que não é vendida fica de fora. A+ sem elegibilidade fica condicionado. |
| US-30-04 | Pacote versionado com diff por campo. Qualquer mudança invalida a revisão anterior. O status fica sempre `not_published`. |

## Arquivos alterados

- `app/agents/specialists.py`: só os quatro agentes acima.
- `app/agents/domain_support.py`: arquivo novo.
- `tests/agents/test_domain_specialists.py`: testes novos.
- `tests/agents/fixtures/specialists_domain.json`: fixture nova, toda marcada `fixture`.
- `_reversa_sdd/implementation/worker_story_audit_agents.json`: só as linhas SPEC-27 a 30.
- `_reversa_sdd/implementation/worker_agents_specialists_domain.md`: evidência por story.
- `_reversa_sdd/implementation/story_status.json` e `STORY_STATUS.md`: regenerados; só essas 16 stories mudaram.

## Testes

| Suíte | Resultado |
|---|---|
| `tests/agents` | 55/55 |
| Local, sem integration/e2e/ops | 849/850 |

A única falha é `test_capabilities_reports_sp_api_and_context_blockers`, que já falha no commit base sem as mudanças. Ela parece depender de ambiente.

Para reproduzir, dentro do worktree:

```
python -m pytest tests/agents -q
```

## O que ainda depende de fora

- **SPEC-27:** conector real de avisos, envio autorizado ao suporte e captura da resposta.
- **SPEC-28:** schema de categoria e direitos de contribuição da Amazon, readback real.
- **SPEC-29:** fonte de pesquisa com volume medido, observações reais de concorrentes.
- **SPEC-30:** validação oficial de listing e publicação, produção de ativos, elegibilidade A+.
- **Todas:** revisão funcional humana.

## Riscos e pontos abertos

- Uma ferramenta externa commitou sozinha no worktree. A mensagem do commit `7613c0a` diz "SPEC-27 to 38", quando o escopo real é 27 a 30.
- `~/.reversa/reversa-config.json` tem `allowLegacyEdits: false`, o que conflita com estas edições. Falta Sergio decidir se mantém a trava.
