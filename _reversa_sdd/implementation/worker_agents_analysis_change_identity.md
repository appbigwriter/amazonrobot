# Worker agents — identidade normalizada na avaliação de mudanças (SPEC-35)

## Entrega

`evaluate_change` agora normaliza `metric_id`, `scope` e `currency` antes de
comparar baseline/current, alinhando o resultado direto ao gate de qualidade de
séries. Moeda malformada retorna `currency_invalid`; não há coerção de objetos
ou inferência de FX.

## Verificação

- `python -m pytest -q tests/test_analysis_quality.py tests/test_result_reports.py tests/test_metric_quality.py tests/test_metrics.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

Escopo ausente continua permitido para compatibilidade com observações mínimas;
na avaliação de mudança, porém, a ausência em qualquer período agora mantém o
resultado inconclusivo. Relatórios completos devem fornecer contexto e
evidências. Nenhuma API externa é consultada.
