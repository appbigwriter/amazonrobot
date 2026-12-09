# Worker agents — validação de margem com receita ausente (SPEC-33 / SPEC-05)

## Entrega

`calculate_margin` valida custos, chaves e requisitos antes de retornar receita
ausente. O estado `unavailable` agora preserva custos normalizados e custos
faltantes; custos negativos, infinitos ou malformados continuam falhando com
erro estável em vez de serem aceitos pelo caminho de ausência.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

Receita ausente permanece indisponível e não é inferida a partir dos custos;
nenhuma margem ou lucro é prometido e nenhuma API externa é acessada.
