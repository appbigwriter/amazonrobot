# Worker agents — envelope de orçamento e exposição (SPEC-46)

## Escopo

Implementação standalone do contrato de composição de envelope e exposição
contínua. Os valores são entradas observadas/sintéticas; o módulo não consulta
Ads, não altera campanhas, não recalcula autorização no navegador e não promete
teto externo.

## Stories cobertas

| Story | Status local | Evidência |
|---|---|---|
| US-46-01 Mostrar envelope/composição | implementado para revisão | `build_envelope_snapshot` expõe limite, gasto, reserva, estimativa, margem, fórmula e saldo; moedas incompatíveis bloqueiam consolidação. |
| US-46-02 Expor incerteza/política | implementado para revisão | gasto desconhecido retorna `exposure_unknown`; referências duplicadas são rejeitadas; `assess_freshness` bloqueia aumento em dado stale ou policy revision alterada. |
| US-46-03 Consumir limites econômicos validados | implementado para revisão | snapshot preserva `policy_revision`, moeda, período e `native_limit_verified`; limite não verificado fica `estimated`, sem garantia. |
| US-46-04 Acompanhar exposição Ads | implementado para revisão | frescor, exposição desconhecida e proposta de contenção são explícitos; `request_containment` nunca executa mutação. |

## Arquivos

- `src/team_amazon/exposure.py` — composição, consolidação, frescor e proposta
  de contenção.
- `tests/test_exposure.py` — 11 cenários de fórmula, desconhecido, excesso,
  moeda/período, stale, política e autorização.

## Verificação

```text
python -m pytest -q tests/test_exposure.py
11 passed in 0.08s

Regressão de agentes/domínios/orquestrador:
210 passed in 0.69s
```

## Revisão de segurança, evidência e idempotência

- `available_exposure` negativo permanece visível; não é truncado nem ocultado.
- Reservas e estimativas têm referências únicas; uma mesma exposição não pode
  ser contada nos dois componentes.
- Currency/period mismatch e gasto desconhecido impedem soma silenciosa.
- `request_containment` apenas cria proposta `executed=False`; autorização,
  executor, pausa de campanha e reconciliação de resultado ficam fora do módulo.
- Sem chamadas externas, Supabase, leitura de `.env` ou campanhas reais.

## Limitações

Persistência do snapshot, ingestão de leitura Ads, tolerância oficial de atraso,
política de contenção e autorização no servidor ainda precisam ser integradas
pelo root. O contrato não substitui um ledger financeiro nem garante que o
limite nativo de um provedor seja absoluto.
