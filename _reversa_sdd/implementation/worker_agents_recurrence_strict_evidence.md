# Worker agents — evidência estrita em recorrência (SPEC-06/SPEC-13)

## Objetivo

Evitar que uma recorrência reabra investigação com referência não resolvida,
mantendo a decisão idempotente e sem reabrir/dispatch automático.

## Entregas

- `src/team_amazon/case_lifecycle.py`: `record_case_recurrence` aceita
  `strict_evidence=True` e exige referências vinculadas, utilizáveis e no
  contexto do caso.
- `tests/test_case_lifecycle.py`: cobertura de recorrência estrita com ID
  desconhecido e com vínculo ativo.

## Histórias cobertas

- US-06-04: registrar recorrência com prova antes de follow-up.
- US-13-02: referências de recorrência são evidências locais verificáveis.

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
30 passed in 0.13s

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
137 passed in 0.33s
```

## Limitações e autorização

O parâmetro permanece opt-in para compatibilidade com adapters que ainda não
resolveram IDs; o serviço raiz deve habilitá-lo em produção. A função não
reabre casos nem cria tarefas. Nenhuma integração externa, credencial, Supabase
ou Amazon foi usada.
