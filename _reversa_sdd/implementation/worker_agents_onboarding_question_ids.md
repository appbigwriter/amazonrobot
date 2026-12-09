# Worker agents — IDs estáveis para entrevista adaptativa (SPEC-11 / US-11-03)

## Entrega

- `next_onboarding_questions` agora retorna `question_id` determinístico para
  cada lacuna (`missing:<field>`) e contradição (`resolve:<field>`).
- O retorno inclui `question_ids` na mesma ordem da lista, permitindo retomada,
  foco e telemetria sem comparar texto livre.
- A lógica existente continua omitindo respostas conhecidas e mantém pedido
  explícito para resolver contradições; nenhuma escolha é feita em silêncio.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| US-11-03 — conduzir entrevista adaptativa | reforçado | IDs estáveis distinguem lacuna de resolução e evitam perguntas redundantes |
| US-11-01 — salvar operação e progresso | reforçado | retomada pode reconciliar perguntas por identidade, não por texto |

## Testes

```text
python -m pytest -q tests/test_onboarding_flow.py
15 passed

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
163 passed
```

## Limitações e revisão

- IDs são locais e determinísticos por campo; mudanças no modelo de perguntas
  exigem versionamento do contrato se o cliente persistir IDs entre versões.
- A entrevista continua pura: não inicia diagnóstico, não chama Amazon,
  Supabase ou LLM e não altera permissões.
