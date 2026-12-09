# Worker agents — comparação de resultados e limitações (SPEC-21 US-21-03)

## Objetivo

Gerar relatório comparável por contexto/período, sem somar moedas/escopos
incompatíveis e sem interpretar diferença observada como causalidade.

## Entrega

`src/team_amazon/result_reports.py` expõe `build_comparison_report`:

- valida contexto, período e duas observações rastreáveis;
- reutiliza qualidade de série e comparação de análise;
- bloqueia moeda/escopo incompatível e cobertura stale/missing como
  `inconclusive`, sem converter ausência em zero;
- preserva fontes, evidências, confounders, limitações e escopo exportável;
- retorna `causal_claim=False` e `external_mutation=not_executed`.

## Story coberta

| Story | Status local | Evidência |
|---|---|---|
| US-21-03 Comparar resultados/limitações | implementado para revisão | comparação compatível, incompatibilidade e confounders cobertos em 7 testes. |

## Verificação

```text
python -m pytest -q tests/test_result_reports.py
7 passed in 0.06s

Regressão de agentes/domínios/orquestrador:
320 passed in 0.88s
```

## Limitações

Nenhuma fonte externa, exportação ou Supabase foi acessada. Persistência do
snapshot, autorização de exportação, expiração de arquivo e histórico/auditoria
ficam para o serviço root.
