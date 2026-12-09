# Worker agents — guardas de limite comercial (S18 / US-18-04)

## Entrega

Endurecido `propose_price_limit` em `src/team_amazon/pricing_scenarios.py` para
tratar a saída de simulação como uma fronteira de dados não confiável. Um
payload marcado `ready_for_review` só pode produzir limite quando contém uma
lista não vazia de cenários, identidade, preço, contribuição finita e moeda
consistente. Payload ausente, corrompido ou com moeda divergente retorna
`pending` sem limite e sem mutação externa; não há exceção de `Decimal`,
`KeyError` ou seleção parcial de cenário.

## Stories / critérios

| Story | Status local | Evidência |
|---|---|---|
| US-18-04 Preparar mudança comercial controlada | fechado para revisão local | limite continua `approval_required=True`; payload inválido não prepara alteração. |
| US-18-03 Comparar preço e logística | reforço de contrato | limite só consome cenários com moeda e contribuição verificáveis. |

## Verificação

- `python -m pytest -q tests/test_pricing_scenarios.py` — **12 passed**.
- `python -m pytest -q tests/test_pricing_scenarios.py tests/test_economics_api.py` — **15 passed** (420 warnings de dependência FastAPI já existentes).
- Casos adicionados: contribuição não numérica, moeda divergente e item de cenário não mapeável.

## Revisão de segurança e limites

- Autorização: o retorno continua somente proposta; aprovação nunca é inferida.
- Evidência: a simulação de origem já exige `evidence_refs`; esta função não cria evidência nova nem aceita cenário incompleto como pronto.
- Idempotência: função pura e determinística; não persiste nem executa comandos externos.
- Persistência/API e atualização de oferta permanecem responsabilidade do serviço/root; nenhum Amazon, Supabase ou `.env` foi acessado.
