# Worker agents — contexto textual no cálculo de métrica (SPEC-05)

## Entrega

`calculate` agora exige `scope` e `source` textuais, impedindo que objetos ou
valores nulos sejam refletidos como contexto de uma métrica. Os defaults vazios
continuam válidos para cálculos locais sem contexto declarado.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O cálculo não valida semântica de IDs nem autorização de escopo; isso continua
responsabilidade do serviço/orquestrador. Nenhuma API externa é acessada.
