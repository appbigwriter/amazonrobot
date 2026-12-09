# Worker agents — política de preferências e entrega (SPEC-24 S22)

## Objetivo

Avaliar preferências de notificações sem confundir silenciamento com autorização
ou estado de entrega.

## Entrega

`src/team_amazon/notification_policy.py` expõe
`evaluate_notification_policy`:

- suporta `immediate`, `digest` e `off` separadamente;
- aplica `minimum_severity` e janela silenciosa atravessando meia-noite;
- notificação crítica pode atravessar janela silenciosa;
- canal externo sem destino configurado/autorização retorna `pending` com
  lacunas, sem teste de envio;
- decisão retorna `eligible_for_delivery`, `queued_digest` ou `suppressed`,
  sempre `external_mutation=not_executed`.

## Stories cobertas

| Story | Status local | Evidência |
|---|---|---|
| US-24-03 Configurar preferências/canais | implementado para revisão | frequência, limiar, janela e canais externos testados. |
| US-24-04 Acompanhar entrega/acesso | preparado para integração | política não equivale a despacho; entrega/reconciliação permanecem separadas. |

## Verificação

```text
python -m pytest -q tests/test_notification_policy.py
8 passed in 0.07s

Regressão de agentes/domínios/orquestrador:
343 passed in 1.07s
```

## Limitações

Nenhum canal externo, Supabase, Amazon ou `.env` foi acessado. Persistência de
preferências, timezone real, executor, auditoria e reconciliação continuam para
integração root.
