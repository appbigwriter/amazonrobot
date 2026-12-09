# Worker agents — guard de ativação Custom (SPEC-31 / SPEC-08)

## Objetivo

Impedir que uma proposta Custom aprovada seja ativada com contexto, modelo ou
regra stale. O resultado é somente um handoff revalidado para executor
posterior.

## Entrega

`prepare_custom_activation` em `src/team_amazon/custom_proposals.py` exige:

- status `approved` e `authorization_ref` idêntico ao aprovado;
- `account_id`, `marketplace_id` e `product_id` iguais ao contexto atual;
- versão atual do modelo igual à versão da proposta;
- versão atual da regra igual à regra usada na proposta;
- especificação de produção não vazia, ator e correlação.

Retorna `pending_external`, `activation_status=not_started`,
`activation_requested=False`, `verify_after=True` e `external_mutation=not_executed`.
Versão stale ou contexto/autorização incompatível bloqueiam antes do handoff.

## Stories cobertas

| Story | Status local | Evidência |
|---|---|---|
| US-31-04 Fluxo até produção | implementado para revisão | handoff só após revalidação do modelo/regra e especificação. |
| US-08-02 Autorizar operação | implementado para revisão | autorização é reaplicada no momento do handoff. |
| US-08-03 Reconciliar execução | preparado para integração | `verify_after=True`; executor/reconciliação permanecem separados. |

## Verificação

```text
python -m pytest -q tests/test_custom_proposals.py
11 passed in 0.06s

Regressão de agentes/domínios/orquestrador:
260 passed in 0.76s
```

## Limitações

Nenhuma ativação, adesão Custom, fila de produção, Amazon ou Supabase foi
acessada. Root deve conectar o handoff ao persistence/executor real com RLS,
auditoria, idempotência e confirmação posterior.
