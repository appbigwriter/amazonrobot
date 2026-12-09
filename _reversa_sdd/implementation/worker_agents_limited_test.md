# Worker agents — teste limitado de campanha (SPEC-16 US-16-02)

## Objetivo

Preparar uma proposta de teste de demanda com limites explícitos, sem iniciar
campanha, reservar verba ou tratar estoque desconhecido como capacidade.

## Entrega

`src/team_amazon/limited_test.py` expõe `prepare_limited_test`:

- exige prontidão/evidência do produto e modelo econômico com `cost_version` e
  evidências;
- exige inventário observado, segmentação, orçamento/policy ref, duração e
  stop rules;
- diferencia estoque desconhecido (`pending`) de zero/insuficiente
  (`not_recommended`);
- retorna proposta `eligible_for_review` com `execution_status=not_started`,
  `authorization_required=True` e `external_mutation=not_executed`.

## Story coberta

| Story | Status local | Evidência |
|---|---|---|
| US-16-02 Preparar teste limitado | implementado para revisão | proposta completa e bloqueios operacionais cobertos em 8 testes. |

## Verificação

```text
python -m pytest -q tests/test_limited_test.py
8 passed in 0.07s

Regressão de agentes/domínios/orquestrador:
297 passed in 1.00s
```

## Limitações

Nenhuma campanha, Ads, Amazon, Supabase ou `.env` foi acessada. Reserva de
orçamento, autorização no servidor, executor e reconciliação continuam fora do
contrato standalone.
