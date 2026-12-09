# Worker agents — evidências do baseline/current na mudança (SPEC-35)

## Entrega

`evaluate_change` agora incorpora `evidence_refs` presentes nas observações de
baseline e current junto às referências explícitas da chamada, preservando
ordem e deduplicação. Referências inválidas falham com
`evidence_refs_invalid`, evitando uma comparação sem trilha documental.

## Verificação

- `python -m pytest -q tests/test_analysis_quality.py tests/test_result_reports.py tests/test_metric_quality.py tests/test_metrics.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

As referências são identificadores fornecidos pelo chamador; o módulo não
resolve documentos nem verifica permissões, e não acessa serviços externos.
