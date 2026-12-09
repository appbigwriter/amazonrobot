# Worker agents — conflito de payload em recorrência (SPEC-06)

## Objetivo

Distinguir retry idempotente de reutilização indevida da mesma chave com outra
proveniência. A chave continua deduplicando apenas quando as referências de
evidência são iguais.

## Entregas

- `src/team_amazon/case_lifecycle.py`: `record_case_recurrence` compara
  `evidence_refs` normalizadas da recorrência existente; divergência retorna
  `recurrence_payload_conflict` sem alterar versão, eventos ou estado.
- `tests/test_case_lifecycle.py`: regressão para retry igual e payload
  divergente.

## Histórias cobertas

- US-06-04: recorrência idempotente e sem repetição cega.
- US-07-02: conflito de versão/payload explicitamente encaminhado.

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
34 passed in 0.18s

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
141 passed in 0.39s
```

## Limitações e autorização

Somente referências são comparadas; diferenças de `reason` permanecem
compatíveis com retries. O serviço raiz deve persistir conflitos/auditoria e
aplicar autorização. Nenhuma integração externa, credencial, Supabase ou
Amazon foi usada.
