# Worker agents — gate Ads baseado em exposição (SPEC-34 / SPEC-46)

## Objetivo

Conectar o plano revisável de Ads a um snapshot de exposição validado, sem
transformar reserva interna em autorização, sem esconder gasto desconhecido e
sem executar qualquer mutação de campanha.

## Implementação

- `assess_exposure_gate(snapshot, amount, currency)` em
  `src/team_amazon/ads_readiness.py`:
  - passa somente com saldo disponível, moeda compatível e `guaranteed=True`;
  - mantém `exposure_unknown`, `exposure_stale` e `exposure_not_guaranteed`
    como pendências;
  - bloqueia `exposure_currency_mismatch` e `exposure_insufficient`;
  - retorna `external_mutation=not_executed`.
- `prepare_campaign_plan` aceita `exposure_snapshot` opcional e incorpora o
  gate sem alterar o fluxo existente de prontidão, orçamento agregado e
  autorização.

## Stories cobertas

| Story | Status local | Evidência |
|---|---|---|
| US-34-01 Avaliar prontidão | implementado para revisão | gate combina prontidão existente com exposição/frescor/garantia. |
| US-34-02 Preparar campanha revisável | implementado para revisão | plano preserva gate, blockers, moeda, valor e autorização requerida. |
| US-34-03 Executar dentro de limites | preparado para integração | teto insuficiente/moeda divergente bloqueiam antes do envio; executor externo não é chamado. |
| US-34-04 Avaliar resultado | mantido | `evaluate_delivery` continua exigindo atribuição e janela maduras, sem causalidade. |

## Verificação

```text
python -m pytest -q tests/test_ads_readiness.py
13 passed in 0.08s

Regressão de agentes/domínios/orquestrador:
214 passed in 0.70s
```

## Revisão e limitações

- Nenhum endpoint, Ads provider, Supabase ou segredo foi acessado.
- O gate é decisão de revisão, não permissão: o plano mantém
  `authorization_required=True` e `external_mutation=not_executed`.
- Snapshot persistente, reserva concorrente no servidor, executor e
  reconciliação de resultado desconhecido ainda precisam ser integrados pelo
  root. A função não garante teto nativo externo nem pode reverter gasto já
  realizado.
