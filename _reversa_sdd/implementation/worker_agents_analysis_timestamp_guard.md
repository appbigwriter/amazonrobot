# Worker agents — guarda temporal da qualidade analítica (US-35-01/03)

## Entrega

`assess_series_quality` agora valida `observed_at` quando a observação o
fornece: o valor deve ser ISO-8601 e não pode estar no futuro. Timestamps
inválidos ou futuros geram erros de contrato estáveis em vez de uma série
`ready`; ausências continuam sendo tratadas pela lista de lacunas existente.

## Stories / critérios

| Story | Status local | Evidência |
|---|---|---|
| US-35-01 Verificar qualidade para análise | reforçado para revisão | observação futura/malformada não passa como qualidade pronta. |
| US-35-03 Avaliar mudanças e interferências | reforço de proveniência | comparações reutilizam a barreira temporal antes de declarar qualidade. |

## Verificação

- `python -m pytest -q tests/test_analysis_quality.py tests/test_result_reports.py` — **52 passed**.
- `python -m pytest -q tests/test_analysis_quality.py tests/test_result_reports.py tests/test_metric_quality.py tests/test_metrics.py` — **87 passed**.
- Regressões adicionadas para timestamp textual inválido e timestamp futuro.

## Revisão de segurança e limites

- Autorização: cálculo somente local; nenhuma ação de conta/campanha.
- Evidência: timestamp não substitui `evidence_refs`; apenas impede observação temporalmente impossível.
- Idempotência: validação pura, sem persistência ou chamadas externas.
- Supabase, Amazon e `.env` não foram acessados.
