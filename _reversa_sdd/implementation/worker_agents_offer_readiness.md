# Worker agents — oferta, estoque e logística (SPEC-32 / SPEC-18)

## Objetivo

Fechar as stories de oferta/capacidade com um diagnóstico local que não trate
estoque desconhecido como zero, capacidade ausente como ilimitada ou logística
incompatível como opção válida.

## Entrega

`src/team_amazon/offer_readiness.py` expõe:

- `assess_offer`: valida contexto/data, disponibilidade, estado de estoque,
  capacidade por período, fonte e entrega/frete; retorna `ready`, `constrained`,
  `pending` ou `not_recommended`.
- `compare_logistics`: compara alternativas com custo/prazo/fonte, exclui
  modalidade incompatível com Custom e não deixa opção incompleta contaminar as
  demais.
- `propose_operational_limits`: expõe separadamente limite de estoque e
  capacidade, indicando gargalo sem prometer atendimento agregado.

## Stories cobertas

| Story | Status local | Evidência |
|---|---|---|
| US-18-01 Consultar oferta/capacidade | implementado para revisão | disponibilidade, estoque, capacidade e entrega com cobertura explícita. |
| US-18-03 Comparar preço/logística | implementado para revisão | matriz de alternativas com compatibilidade, custo, prazo e fonte. |
| US-18-04 Preparar mudança controlada | preparado para integração | limites são somente proposta, `external_mutation=not_executed`. |
| US-32-01/02/03/04 | implementado para revisão | diagnóstico regional, capacidade, comparação e restrições operacionais. |

## Verificação

```text
python -m pytest -q tests/test_offer_readiness.py
11 passed in 0.05s

Regressão de agentes/domínios/orquestrador:
280 passed in 0.87s
```

## Revisão de segurança e limites

- Sem chamadas Amazon/Supabase, alteração de estoque/preço ou `.env`.
- Valores desconhecidos permanecem pendentes; zero observado é restrição
  distinta.
- Toda capacidade exige unidades/período/fonte; toda alternativa requer custo,
  prazo e origem para ser recomendada.
- Persistência, autoridade de oferta, reservas concorrentes e execução de
  mudanças comerciais continuam responsabilidade do serviço root.
