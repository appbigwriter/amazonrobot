# Recommendation engine review — SPEC-30..38

Implementado em `src/team_amazon/recommendations.py` como função pura, sem dependência de FastAPI, Supabase, Amazon ou LLM.

## Contrato

- `recommend_ads`, `recommend_custom` e `recommend_program` consomem snapshots, métricas, custos e necessidade de personalização fornecidos pelo chamador.
- `recommend` agrega as recomendações e retorna `pending`, `eligible_for_review` ou `not_recommended`.
- Todo item contém `blockers`, `required_evidence`, `evidence_refs` e `next_step`.
- O resultado declara `side_effects=[]`, `enrollment_requested=false` e `ads_mutation_requested=false`.

## Gates cobertos

Inventário ausente/zerado, `buyable` ausente/falso, listing incompleto, custos/margem/moeda, aptidão/capacidade, necessidade de personalização e elegibilidade/disponibilidade local de programas. Fatos conhecidos bloqueiam; fatos ausentes ficam pendentes, sem converter ausência em sucesso.

## Evidência

`tests/test_recommendations.py`: 5 testes aprovados (`python -m pytest -q tests/test_recommendations.py`). Nenhuma chamada externa ou mutação foi feita.

