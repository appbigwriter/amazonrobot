# Worker agents — relatório de exposição Ads multi-campanha (SPEC-16/46)

## Objetivo

Consolidar observações de campanhas sem somar moedas/períodos incompatíveis e
sem tratar gasto stale/unknown como zero ou como saldo disponível.

## Entrega

`src/team_amazon/ads_exposure_report.py` expõe
`build_ads_exposure_report`:

- valida contexto e identidade da campanha;
- bloqueia currency/period mismatch;
- separa `known_spend`, `reserved`, campanhas unknown e stale;
- retorna `partial` e `observed_exposure=None` quando cobertura não é completa;
- nunca produz `available_exposure` a partir de gasto/reserva observados;
- mantém `causal_claim=False` e `external_mutation=not_executed`.

## Stories cobertas

| Story | Status local | Evidência |
|---|---|---|
| US-16-03 Acompanhar gasto/ajustes | implementado para revisão | consolidação separa realizado/reservado e cobertura parcial. |
| US-46-04 Exposição contínua Ads | implementado para revisão | stale/unknown e incompatibilidades são explícitos. |

## Verificação

```text
python -m pytest -q tests/test_ads_exposure_report.py
7 passed in 0.06s

Regressão de agentes/domínios/orquestrador:
335 passed in 0.97s
```

## Limitações

Nenhuma campanha, Amazon, Supabase ou `.env` foi acessada. Persistência,
ingestão de relatórios, política de currency/FX e execução de contenção ficam
para o root; este contrato não autoriza pausa/aumento.
