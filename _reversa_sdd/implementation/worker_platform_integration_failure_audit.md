# Auditoria de falhas da suíte de integração

## Escopo

Foram investigados os sintomas reportados em:

- `tests/test_task_http_integration.py`: resposta `403` onde era esperado `409`.
- `tests/test_vertical_acceptance.py`: resposta `400` na importação Amazon.

## Diagnóstico

### Task HTTP — não reproduzido

O foco isolado passou sem alteração de produção:

```text
python -m pytest -q tests/test_task_http_integration.py
1 passed
```

O teste mantém `409` para `expected_version=99`, `200` para a transição válida e `403` apenas para a verificação humana feita com token de operador. Portanto, não há regressão reproduzível para corrigir nesta rodada; o sintoma anterior deve ser reavaliado contra o checkout/configuração em que ocorreu.

### Vertical acceptance — fixture incompatível

O foco reproduziu `400` em `/api/amazon/import`. A causa foi o fixture usar `marketplace_id=test-market`, enquanto o contrato atual rejeita marketplaces fora da registry local antes de chamar o provider mockado (`unsupported_marketplace`). Isso é comportamento fail-closed esperado, não falha do adaptador.

Correção aplicada somente em `tests/test_vertical_acceptance.py`: usar `A2Q3Y263D00KWC`, marketplace BR presente na registry. Nenhuma chamada Amazon real foi habilitada.

## Verificação final

```text
python -m pytest -q tests/test_vertical_acceptance.py tests/test_task_http_integration.py
2 passed
git diff --check
```

O worktree também contém uma alteração pré-existente e não relacionada em `tests/test_experiment_decisions.py`; ela não foi incluída neste commit.
