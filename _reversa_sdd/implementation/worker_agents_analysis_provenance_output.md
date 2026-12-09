# Worker agents — proveniência preservada na qualidade analítica (SPEC-35)

## Entrega

`assess_series_quality` agora retorna `source_refs` e `observed_at` normalizados
e deduplicados, além de validar sua presença como antes. O relatório passa a
expor a origem temporal e documental usada na verificação, mantendo zero,
ausência e estimativa distintos.

## Verificação

- `python -m pytest -q tests/test_analysis_quality.py tests/test_result_reports.py tests/test_metric_quality.py tests/test_metrics.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O módulo preserva referências fornecidas pelo chamador, mas não resolve URLs,
não valida semântica ISO/fuso e não consulta Amazon, Supabase ou outras fontes.
