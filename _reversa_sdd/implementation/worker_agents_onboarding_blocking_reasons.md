# Worker agents — bloqueios explícitos para início do diagnóstico (SPEC-11 / US-11-04)

## Entrega

- `prepare_diagnostic` agora retorna `blocking_reasons` separado de
  `missing_data`: lacunas do dossiê e falta de `source_access` ficam explícitas.
- Preparações prontas retornam lista vazia; replay de command ID recupera o
  campo do receipt, com fallback compatível para receipts antigos.
- `record_diagnostic_preparation` persiste e compara o campo no modo estrito,
  evitando replay que esconda um bloqueio novo.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| US-11-04 — revisar e iniciar diagnóstico | reforçado | acesso ausente e lacunas têm motivos acionáveis distintos |
| US-11-01 — salvar progresso | reforçado | bloqueios são preservados no receipt e no replay |

## Testes

```text
python -m pytest -q tests/test_onboarding_flow.py
15 passed

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
163 passed
```

## Limitações e revisão

- O campo é derivado do estado local e não afirma disponibilidade real de
  fonte; conectores e autorização continuam responsabilidade do serviço.
- Nenhuma tarefa é criada automaticamente; não houve chamadas externas.
