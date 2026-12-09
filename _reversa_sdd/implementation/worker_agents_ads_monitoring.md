# Worker agents — monitoramento Ads e guardrail de budget (SPEC-16/34/46)

## Objetivo

Completar a camada local de acompanhamento de gasto/reserva e bloquear aumento
quando a informação está stale, desconhecida, policy mudou ou o teto agregado
foi atingido.

## Entrega

`src/team_amazon/ads_monitoring.py` expõe:

- `monitor_ads_budget`: valida escopo/moeda, separa `observed_spend` de
  `reserved`, calcula exposição restante, classifica `current`/`stale`/`paused`
  e indica contenção autorizada sem mutação;
- `assess_ads_adjustment`: bloqueia aumento por guardrail ou teto, deixa
  exposição desconhecida pendente e exige autorização antes de qualquer
  executor.

## Stories cobertas

| Story | Status local | Evidência |
|---|---|---|
| US-16-03 Acompanhar gasto/ajustes | implementado para revisão | gasto/reserva separados e excedente bloqueado. |
| US-34-03 Executar dentro de limites | preparado para integração | stale/unknown/policy change impedem aumento antes do envio. |
| US-46-04 Exposição contínua Ads | implementado para revisão | frescor, política e contenção ficam explícitos. |

## Verificação

```text
python -m pytest -q tests/test_ads_monitoring.py
9 passed in 0.07s

Regressão de agentes/domínios/orquestrador:
313 passed in 0.86s
```

## Limitações

Nenhuma campanha/Ads/Amazon/Supabase foi acessada. O módulo não pausa,
reserva, aumenta teto ou envia ajustes; root deve integrar persistência,
autorização, executor e reconciliação real.
