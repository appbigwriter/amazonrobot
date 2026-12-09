# Worker agents — conflito de recorrência na abertura (SPEC-06/SPEC-07)

## Objetivo

Evitar que a deduplicação por fingerprint oculte uma nova hipótese ou fonte
quando o modo estrito estiver ativo.

## Entregas

- `src/team_amazon/case_lifecycle.py`: `open_case(strict_idempotency=True)`
  também compara hipóteses e `evidence_refs` na deduplicação de recorrência;
  divergência gera `recurrence_payload_conflict`.
- `tests/test_case_lifecycle.py`: cobertura de conflito por hipótese diferente
  com mesma issue/produto/período.

## Histórias cobertas

- US-06-01: abertura de caso sem deduplicação silenciosa de payload.
- US-06-02/US-13-02: hipóteses e evidências divergentes encaminhadas para
  revisão, sem novo caso automático.

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
36 passed in 0.14s

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
143 passed in 0.37s
```

## Limitações e autorização

Comparação estrita é opt-in; o serviço raiz deve habilitá-la em comandos
idempotentes de produção. Nenhuma persistência externa, credencial, Supabase ou
Amazon foi usada.
