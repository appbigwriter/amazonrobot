# Worker agents — contexto textual no relatório analítico (SPEC-21)

## Entrega

`build_comparison_report` agora valida e normaliza `account_id` e
`marketplace_id` quando presentes no contexto. O mesmo mapa canônico é usado
no resultado e em `export_scope`, evitando refletir objetos ou IDs vazios.

## Verificação

- `python -m pytest -q tests/test_result_reports.py tests/test_analysis_quality.py tests/test_metric_quality.py tests/test_metrics.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O contrato não exige conta/marketplace para preservar compatibilidade com
relatórios unitários; autorização e isolamento continuam responsabilidade do
serviço.

`context` e `export_scope` são cópias profundas independentes no resultado,
evitando aliasing mutável entre visualização e exportação, inclusive em listas
aninhadas.

`product_ids`, quando presente, exige IDs textuais, é normalizado e deduplicado.
