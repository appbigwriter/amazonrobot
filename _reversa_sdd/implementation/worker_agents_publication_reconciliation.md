# Worker agents — reconciliação de publicação assistida (SPEC-08 / SPEC-15)

## Objetivo

Distinguir aceitação de despacho, aplicação observada e confirmação de listing,
sem retry cego ou alegação de sucesso após timeout.

## Entrega

- `src/team_amazon/listing_actions.py` inclui `base_version` no handoff assistido.
- `src/team_amazon/publication_reconciliation.py` implementa
  `reconcile_publication`:
  - `accepted` sem readback fica `awaiting_confirmation`;
  - readback de mesmo `base_version` e valores confirma `confirmed`;
  - valores divergentes retornam `partial`; base diferente retorna `stale`;
  - `rejected` é separado de `unknown`/`timeout`;
  - timeout/unknown recomendam reconciliar antes de retry;
  - `idempotency_key` deduplica tentativas anteriores.

## Stories cobertas

| Story | Status local | Evidência |
|---|---|---|
| US-15-04 Acompanhar publicação/confirmação | implementado para revisão | estados accepted/awaiting/confirmed/partial/stale explícitos. |
| US-08-03 Reconciliar resultado | implementado para revisão | timeout/unknown não viram sucesso nem repetição cega. |
| US-08-04 Idempotência/concorrência | preparado para integração | chave idempotente e tentativa anterior são preservadas. |

## Verificação

```text
python -m pytest -q tests/test_publication_reconciliation.py tests/test_listing_actions.py
14 passed in 0.08s

Regressão de agentes/domínios/orquestrador:
257 passed in 0.75s
```

## Limitações

O módulo não chama Amazon, não envia, não consulta estado remoto e não altera
proposta. Root deve conectar o registro ao executor/persistence real, mantendo
correlação, escopo, auditoria e autorização no servidor.
