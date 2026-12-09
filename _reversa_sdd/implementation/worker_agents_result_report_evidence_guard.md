# Worker agents — guarda de evidência em comparação analítica (US-21-03)

## Entrega

`build_comparison_report` agora impede o estado `ready/supported` quando nem
as observações baseline/current nem o relatório fornecem `evidence_refs`.
Nessa condição a saída é `inconclusive`, `coverage=partial`, inclui
`missing_data=["evidence_refs"]` e mantém `causal_claim=False`. Evidência
explicitamente fornecida no relatório continua válida; não há inferência de
fonte nem transformação de lacuna em dado observado.

## Stories / critérios

| Story | Status local | Evidência |
|---|---|---|
| US-21-03 Comparar resultados e limitações | reforçado para revisão | comparação sem origem rastreável não é apresentada como suportada. |
| US-35-03 Avaliar mudanças e interferências | reforço de qualidade | limitações e cobertura parcial são preservadas quando falta evidência. |

## Verificação

- `python -m pytest -q tests/test_result_reports.py` — **12 passed**.
- `python -m pytest -q tests/test_result_reports.py tests/test_analysis_quality.py` — **50 passed**.
- `tests/test_report_compare_api.py` não foi usado como evidência de integração: o caso tentou conexão externa e expirou; nenhum banco foi alterado.

## Revisão de segurança e limites

- Autorização: função somente produz relatório local; nenhuma ação externa.
- Evidência: ausência é explícita e bloqueia estado suportado.
- Idempotência: cálculo puro e determinístico.
- Persistência/API e verificação Supabase permanecem responsabilidade do root; nenhuma credencial foi lida ou impressa.
