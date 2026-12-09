# Worker agents — evidências da linha de base (SPEC-35)

## Entrega

`establish_baseline` aceita `evidence_refs` opcional, valida identificadores,
remove espaços externos e preserva referências deduplicadas no snapshot da
linha de base. Chamadas anteriores sem esse campo continuam válidas.

## Verificação

- `python -m pytest -q tests/test_analysis_quality.py tests/test_result_reports.py tests/test_metric_quality.py tests/test_metrics.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

As referências continuam IDs fornecidos pelo chamador; o módulo não resolve
documentos, autenticação ou fontes Amazon/Supabase.
