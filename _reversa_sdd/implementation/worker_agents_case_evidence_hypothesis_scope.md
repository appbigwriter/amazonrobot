# Worker agents — vínculo hipótese/evidência (SPEC-13)

## Objetivo

Evitar que uma confirmação estrita cite evidência vinculada a outra hipótese do
mesmo caso. A origem precisa estar no caso, utilizável e associada à hipótese
que está sendo decidida.

## Entregas

- `src/team_amazon/case_lifecycle.py`: `validate_case_evidence_refs` aceita
  `hypothesis_id`; `record_finding(strict_evidence=True)` exige correspondência
  e retorna `evidence_hypothesis_mismatch` para vínculo cruzado.
- `tests/test_case_lifecycle.py`: cobertura de vínculo ativo para hipótese
  diferente e rejeição no finding estrito.

## Histórias cobertas

- US-13-02: relacionar hipóteses às evidências corretas.
- US-06-03: confirmação não pode reutilizar prova de hipótese alheia.

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
33 passed in 0.20s

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
140 passed in 0.35s
```

## Limitações e autorização

A checagem de hipótese é aplicada no modo estrito opt-in; o modo legado mantém
IDs não resolvidos para adapters futuros. O serviço raiz deve habilitar a
validação antes de registrar confirmação. Nenhuma integração externa,
credencial, Supabase ou Amazon foi usada.
