# Worker agents — integração de prova estrita no lifecycle (SPEC-06/SPEC-13)

## Objetivo

Permitir que o serviço exija evidência resolvida diretamente nas decisões de
caso, sem quebrar o modo legado usado enquanto adapters ainda resolvem IDs.

## Entregas

- `src/team_amazon/case_lifecycle.py`: `record_finding`, `transition_case`,
  `close_case` e `reopen_case` aceitam `strict_evidence=True`; nesse modo
  chamam `validate_case_evidence_refs` antes de mutar a cópia do caso.
- A flag exige booleano explícito (`strict_evidence_invalid`), evitando
  ativação acidental por valores truthy.
- `tests/test_case_lifecycle.py`: cobertura de finding estrito com ID não
  vinculado, finding estrito com vínculo ativo e flag inválida em transição.

## Histórias cobertas

- US-13-02: hipótese confirmada somente por vínculo local utilizável.
- US-06-03: transições de caso podem exigir prova resolvida antes de concluir.
- PRD-RF-08/39/42: decisão separada de mutação e contexto preservado.

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
28 passed in 0.18s

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
135 passed in 0.40s
```

## Limitações e autorização

O padrão continua `False` por compatibilidade; o serviço raiz deve habilitar o
modo estrito nas rotas de confirmação, fechamento e reabertura após validar
permissão. Nenhuma persistência externa, credencial, Supabase ou Amazon foi
acessada.
