# Worker agents — evidência de confirmação de publicação (SPEC-15 / US-15-04)

## Objetivo

Endurecer a reconciliação do handoff assistido para separar aceite do provedor,
leitura confirmatória e aplicação parcial. Campos divergentes permanecem
pendentes e carregam a evidência disponível, sem declarar publicação.

## Entregas

- `src/team_amazon/publication_reconciliation.py`
  - normalização/validação de `evidence_refs` e `field_evidence` do readback;
  - `missing_data=confirmation_readback` em timeout/unknown/sem leitura;
  - `pending_fields` e `missing_evidence` em aplicação parcial;
  - base stale explicitamente exige revalidação.
- `tests/test_publication_reconciliation.py`: cobertura de pendências de
  confirmação, evidência por campo e entrada de evidência inválida.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-15-04 Acompanhar publicação e confirmação | implementado para revisão | accepted sem readback permanece aguardando; partial/stale expõem campos pendentes, evidência e próxima ação. |
| US-08-03 Reconciliar resultado | reforçado | timeout/unknown preservam `confirmation_readback` e não permitem retry cego. |

## Verificação

```text
python -m pytest -q tests/test_publication_reconciliation.py tests/test_listing_actions.py
19 passed in 0.10s
```

## Limites e autorização

- Nenhuma chamada Amazon, Supabase ou executor externo foi feita; o resultado
  continua com `external_mutation=not_executed`.
- A função não infere sucesso comercial nem corrige campos; apenas reconcilia
  o readback fornecido e preserva pendências.
- Persistência da tentativa, autorização do handoff e leitura real continuam
  responsabilidade da API/serviço raiz, com contexto e correlação auditáveis.
