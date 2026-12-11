# Worker agents — especialistas de domínio (SPEC-27 a SPEC-30)

Frente delegada pelo `docs/DELEGACAO_IA_3_ESPECIALISTAS.md`. Branch `codex/specialists-domain`.

Todos os agentes rodam em modo local e determinístico. Nenhum deles chama SP-API, Amazon Ads, Amazon Custom ou suporte, e nenhum lê `.env`. Toda saída traz `external_mutation: not_executed`, o escopo autorizado (`account_id`, `marketplace_id`, `product_ids`), a versão do contrato (`domain-specialists/1`) e o bloco `statements`, que separa fato observado, hipótese, recomendação, dado ausente e ação que exigiria autorização. Toda proposta sai com `authorization_required: true`.

## Contrato comum

- Payload que não é objeto, ou escopo que não é objeto: `failed` com `errors[0].code` (`invalid_payload`, `invalid_scope`).
- Escopo sem conta ou marketplace: `waiting_data` com `missing_scope:*`.
- Produto fora de `product_ids` ou marketplace diferente do escopo: `failed` com `product_scope_mismatch` ou `marketplace_scope_mismatch`.
- Registro de outra conta ou marketplace dentro do payload é descartado e listado como rejeitado, sem expor os dados dele.
- Cada registro informa `provenance` (`fixture`, `assisted`, `observed`); o que vier sem rótulo aparece como `unlabeled` nas limitações.

## Stories

| Story | O que foi implementado | Teste |
|---|---|---|
| US-27-01 | Inventário com origem, data, escopo, texto original e procedência; cobertura `observed`, `partial` ou `unavailable`; `health_claim: not_asserted` sempre. | `test_us_27_01_*` |
| US-27-02 | Matriz aviso/regra/documento; regra de outro marketplace fica `to_validate`; regras aplicáveis conflitantes viram pendência e bloqueiam publicação afetada. | `test_us_27_02_*` |
| US-27-03 | Plano por gravidade com responsável, documentos, critério de resolução e handoff; pedido de envio sem autorização gera só rascunho `not_sent`. | `test_us_27_03_*` |
| US-27-04 | Verificação contra leitura posterior com fonte e data; ausência na leitura não conta como resolução; submissão sem resposta fica `awaiting_dependency`; recorrência contada pelo histórico. | `test_us_27_04_*` |
| US-28-01 | Mapa de identidades com chave composta conta/marketplace/SKU; ofertas separadas; SKU de outra conta não é unido; SKU com dois ASINs bloqueia mutação. | `test_us_28_01_*` |
| US-28-02 | Relatório por campo (`divergent`, `unavailable`, `invalid_type`, `consistent`) com fonte da ficha e do requisito; requisito de outro marketplace não é aplicado; cobertura parcial declarada. | `test_us_28_02_*` |
| US-28-03 | Correspondência comprovada leva a `existing_offer`; caminho pedido sem evidência é recusado; sem checagem de existência fica `needs_review`; família de variação sem regra validada fica pendente. | `test_us_28_03_*` |
| US-28-04 | Diff por campo com origem, base_version e editabilidade; campos de texto vão para Conteúdo; base desatualizada bloqueia; conferência exige readback; rejeição preservada com dados sensíveis removidos. | `test_us_28_04_*` |
| US-29-01 | Mapa de intenções por necessidade, com atributo comprovado, fonte e tipo de consulta (marca/genérica); termo incompatível excluído com justificativa; deduplicação sem apagar diferença de necessidade. | `test_us_29_01_*` |
| US-29-02 | Quadro com preço, frete, personalização, moeda e data; sem frete ou com moedas diferentes não há conclusão; observações conflitantes preservadas; outro marketplace não é extrapolado; amostra pequena sinalizada. | `test_us_29_02_*` |
| US-29-03 | Fila priorizada com benefício, dependências e próximo responsável; volume sem fonte não entra na pontuação nem no briefing; busca isolada não vira diagnóstico de desindexação. | `test_us_29_03_*` |
| US-29-04 | Briefing versionado por hash determinístico, com intenções, termos e limites; fonte mais velha que o prazo exige revalidação; feedback de uso registrado. | `test_us_29_04_*` |
| US-30-01 | Checklist de alegações com fonte; dimensões conflitantes deixam o campo pendente; certificação sem prova vira pergunta e não entra no título. | `test_us_30_01_*` |
| US-30-02 | Composição determinística a partir da ficha e das alegações comprovadas, ou validação do rascunho fornecido; limites só vêm de regras consultadas; sem regra a validação é parcial. | `test_us_30_02_*` |
| US-30-03 | Roteiro visual ordenado com objetivo, estágio e requisitos; ativo sem direito de uso ou com opção não vendida é excluído; A+ sem elegibilidade fica condicionado, sem promessa de publicação. | `test_us_30_03_*` |
| US-30-04 | Pacote versionado com diff por campo, fontes e pendências; revisão de versão anterior é invalidada quando o pacote muda; `publication_status: not_published`. | `test_us_30_04_*` |

Fixtures: `tests/agents/fixtures/specialists_domain.json`, todas com `provenance: fixture`.

## O que continua pendente (status `partial`)

- SPEC-27: conector real de avisos da conta, envio autorizado ao suporte e captura de resposta, revisão funcional humana.
- SPEC-28: schema de categoria e direitos de contribuição da Amazon no marketplace configurado, readback real após submissão autorizada, revisão humana.
- SPEC-29: fonte de pesquisa autorizada com volume medido, observações reais de concorrentes, revisão humana.
- SPEC-30: validação oficial de schema e publicação autorizada, produção de ativos visuais, confirmação de elegibilidade A+, revisão humana.

## Correções da revisão (`docs/CORRECOES_IA_ESPECIALISTAS.md`)

| Story | Correção | Testes (`tests/agents/test_domain_specialists_corrections.py`) |
|---|---|---|
| US-29-02 | Registros de outra conta, outro marketplace ou ambos (alternativas, termos e oportunidades) são descartados antes de qualquer cópia; só índice e motivo ficam em `rejected_records`. | `test_us_29_02_out_of_scope_records_leave_no_trace[account/marketplace/both]` |
| US-27-04 | A resolução exige o mesmo aviso no mesmo escopo, fonte identificada e instante com fuso estritamente posterior ao do aviso. | `test_us_27_04_*` (posterior, offsets, anterior, igual, ausente, inválido, sem fuso, sem fonte, ID em outra conta, outro marketplace, desaparecimento) |
| US-28-04 | O readback precisa bater com conta, marketplace, produto e `proposal_ref` (quando informado), ter fonte, instante válido posterior a `submitted_at` e trazer cada campo alterado explicitamente. Valores de readback fora do contexto não são ecoados. | `test_us_28_04_*` (aguardando, confirmado, 12 bloqueios, não-eco, sem `submitted_at`, campo nulo omitido) |
| US-30-04 | A versão do pacote inclui conta, marketplace, produto, campos com fontes, alegações com evidências e hash completo de cada ativo. Pacote idêntico mantém a versão. | `test_us_30_04_*` (idêntico, evidência, produto, escopo, ativo) |

Nos testes que já existiam, as asserções de readback e de alternativa excluída foram atualizadas para o contrato mais estrito.
