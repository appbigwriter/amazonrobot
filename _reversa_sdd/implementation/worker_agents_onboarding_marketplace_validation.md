# Worker agents — validação do marketplace no onboarding (SPEC-11 / US-11-01)

## Entrega

- `create_onboarding_session` aceita marketplace ausente como lacuna, mas
  rejeita valor não textual/vazio em vez de tratá-lo como conhecido.
- `save_onboarding_answer` aplica a mesma validação quando o marketplace é
  informado pela entrevista; `None`/`not_known` continua sendo lacuna explícita.
- Isso evita que valores truthy inválidos liberem diagnóstico ou escondam
  pendência obrigatória.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| US-11-01 — salvar operação e progresso | reforçado | marketplace inválido falha sem perder respostas anteriores |
| US-11-04 — revisar e iniciar diagnóstico | reforçado | dossiê não fica pronto por valor de marketplace não textual |

## Testes

```text
python -m pytest -q tests/test_onboarding_flow.py
16 passed

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
164 passed
```

## Limitações e revisão

- A validação não consulta catálogo Amazon nem verifica se o ID existe no
  marketplace; isso permanece dependência de leitura autorizada posterior.
- O valor ausente continua `waiting_data`, sem inferência ou fallback.
