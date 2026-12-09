# Worker agents — idempotência estrita na abertura de caso (SPEC-06/SPEC-07)

## Objetivo

Evitar que uma chave de idempotência seja reutilizada para payload materialmente
diferente, especialmente com outra referência de evidência.

## Entregas

- `src/team_amazon/case_lifecycle.py`: `open_case(strict_idempotency=True)`
  compara issue, hipóteses, produtos, período e referências; divergência gera
  `idempotency_payload_conflict` sem criar caso.
- Modo legado continua deduplicando por chave para compatibilidade.
- `tests/test_case_lifecycle.py`: cobertura de retry idêntico, conflito de
  evidência e flag inválida.

## Histórias cobertas

- US-06-01: abrir caso sem duplicação cega.
- US-07-02: conflito de payload encaminhado explicitamente.

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
35 passed in 0.16s

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
142 passed in 0.32s
```

## Limitações e autorização

O modo estrito é opt-in; serviços novos devem habilitá-lo ao usar idempotency
keys. O módulo não persiste, não envia mensagens e não acessa Amazon/Supabase.
