# Worker agents — cenários de preço e limites comerciais (SPEC-33 / SPEC-18)

## Objetivo

Fechar um slice S16/S18 para comparar preço e desconto usando custos
explicitamente declarados, sem inferir Ads/impostos/FX e sem alterar oferta.

## Entrega

`src/team_amazon/pricing_scenarios.py` expõe:

- `simulate_price_scenarios`: aceita preço explícito ou desconto (não ambos),
  reaproveita `EconomicInputs`, preserva moeda/cost version/evidências e marca
  Ads ausente como `unknown`/pendência.
- `propose_price_limit`: seleciona cenário somente quando todos os dados estão
  completos e a contribuição mínima explícita é atendida; saída requer revisão
  e aprovação, sem mutação.

## Stories cobertas

| Story | Status local | Evidência |
|---|---|---|
| US-33-02 Calcular contribuição | implementado para revisão | cenários reutilizam economia por item e fórmula declarada. |
| US-33-03 Simular preço/desconto/aquisição | implementado para revisão | preço, desconto e Ads declarado são comparáveis; ausência não vira zero. |
| US-33-04 Propor/revisar limites | preparado para integração | limite contém cenário fonte e `approval_required=True`; não concede orçamento. |
| US-18-03 Comparar preço/logística | preparado para integração | saída pode ser combinada com `offer_readiness` sem alterar oferta. |

## Verificação

```text
python -m pytest -q tests/test_pricing_scenarios.py
9 passed in 0.16s

Regressão de agentes/domínios/orquestrador:
289 passed in 0.83s
```

## Revisão e limites

- Nenhuma API Amazon, Supabase ou `.env` foi acessada.
- Moedas, custos, taxa e impostos não são inferidos; `EconomicInputs` mantém
  sua validação de moeda/precisão.
- Cenário não equivale a preço publicado, margem garantida ou autorização Ads.
- Persistência/versionamento de cost model, aprovação financeira, executor e
  integração com oferta ficam para o root.
