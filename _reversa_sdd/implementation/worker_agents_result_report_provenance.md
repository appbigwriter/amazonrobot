# Worker agents — proveniência no envelope do relatório (SPEC-21 / SPEC-35)

## Entrega

`build_comparison_report` agora expõe `source_refs`, `observed_at` e `statuses`
no nível superior, além do bloco detalhado `quality`. Consumidores podem
renderizar origem, atualização, estado e `observation_periods` sem
reimplementar a leitura interna.

O período solicitado do relatório também exige `from`/`to` textuais não vazios
e é normalizado; timezone, quando fornecido, segue a mesma regra.

Referências explícitas do relatório também são normalizadas e deduplicadas
antes de compor o envelope final.

O envelope também propaga `status_counts` e `observation_count` para consumo
direto da UI/exportação.

`missing_data` é exposto diretamente para que um relatório inconclusivo mostre
suas lacunas sem interpretar `limitations`.

`classification`, `reason` e `next_action` também são expostos diretamente,
mantendo `comparison` como fonte detalhada.

`delta` é propagado quando disponível; sua presença não representa causalidade
ou sucesso comercial.

`confounders` também é exposto como lista normalizada, inclusive quando vazio.

## Verificação

- `python -m pytest -q tests/test_result_reports.py tests/test_analysis_quality.py tests/test_metric_quality.py tests/test_metrics.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O envelope apenas propaga metadados fornecidos; não verifica autenticidade,
frescor externo ou causalidade.
