# Worker agents — registro de decisão experimental (SPEC-16 / SPEC-36)

## Objetivo

Vincular avaliação de experimento a decisão/revisor sem alterar versão, regra ou
critério retrospectivamente e sem executar intervenção externa.

## Entrega

`src/team_amazon/experiment_decisions.py` expõe
`record_experiment_decision`:

- exige identidade e versão iguais entre plano e avaliação;
- exige regras e evidências da avaliação;
- permite `maintain`, `revise`, `stop` ou `collect_more_data`;
- impede fechar resultado inconclusivo com `maintain`/`stop`;
- preserva decisão_rules, sample_count, causal_claim e evidências;
- retorna `closed` apenas para resultado favorável/desfavorável;
  inconclusivo permanece `evaluating`.

## Stories cobertas

| Story | Status local | Evidência |
|---|---|---|
| US-16-04 Relacionar experimento/decisão | implementado para revisão | registro exige avaliação vinculada e próximo passo explícito. |
| US-36-04 Avaliar/registrar decisão | implementado para revisão | regras originais e limitações preservadas. |
| US-36-02 Vincular autorização | preparado para integração | versão stale/identidade divergente bloqueiam antes de decisão. |

## Verificação

```text
python -m pytest -q tests/test_experiment_decisions.py
7 passed in 0.06s

Regressão de agentes/domínios/orquestrador:
304 passed in 1.08s
```

## Limitações

Nenhuma execução de experimento, Ads, Amazon, Supabase ou `.env` foi feita. O
serviço root deve persistir decisão/auditoria, aplicar autorização e conectar
qualquer intervenção ao executor separado.
