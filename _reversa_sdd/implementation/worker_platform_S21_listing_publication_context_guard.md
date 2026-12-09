# Worker Platform — S21 — contexto do handoff assistido de listing

## Escopo

Evitar handoff de proposta Amazon para operação/conta diferentes quando a
proposta contém esses vínculos contextuais.

## Implementado

- `prepare_assisted_publication` continua exigindo marketplace coincidente;
- quando presentes, `operation_id` e `account_id` da proposta precisam
  coincidir com o contexto do handoff;
- propostas legadas sem esses campos continuam compatíveis;
- divergência falha com `publication_context_mismatch` antes de qualquer ação
  externa;
- adicionados testes para operação e conta cruzadas.

## Arquivos

- `src/team_amazon/listing_actions.py`
- `tests/test_listing_actions.py`

## Verificação

- `python -m pytest tests/test_listing_actions.py tests/test_publication_reconciliation.py -q` — 20 passed.
- `python -m compileall -q src/team_amazon tests/test_listing_actions.py tests/test_publication_reconciliation.py` — OK.
- `git diff --check` — OK.

## Pendências

- Publicação externa permanece desabilitada; o handoff continua assistido e
  exige reconciliação posterior.
