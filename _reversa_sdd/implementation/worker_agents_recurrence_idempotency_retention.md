# Worker agents — idempotência de recorrência sob retenção (SPEC-06/SPEC-13)

## Objetivo

Manter retries idempotentes de uma recorrência já registrada mesmo quando sua
evidência mudou de estado depois; nenhuma nova mutação deve ser criada no retry.

## Entregas

- `src/team_amazon/case_lifecycle.py`: `record_case_recurrence` identifica a
  recorrência existente antes da validação estrita de retenção; retries retornam
  deduplicação sem reabrir, alterar versão ou criar evento.
- `tests/test_case_lifecycle.py`: regressão com evidência ativa no registro,
  arquivamento posterior e retry estrito idempotente.

## Histórias cobertas

- US-06-04: recorrência/follow-up idempotentes e controlados.
- US-13-02: mudança de retenção não duplica decisão já persistida.

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
34 passed in 0.19s

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
141 passed in 0.39s
```

## Limitações e autorização

O retry exige a mesma chave de recorrência e versão atual; a validação estrita
continua obrigatória para novos registros. O módulo não reabre casos nem acessa
persistência externa. Nenhuma credencial, Supabase ou Amazon foi usada.
