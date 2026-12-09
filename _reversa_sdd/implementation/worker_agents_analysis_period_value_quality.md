# Worker agents — período e valor observados na qualidade analítica (SPEC-35)

## Entrega

`assess_series_quality` agora valida que valores presentes sejam numéricos e
finitos, sem impor sinal (métricas de contribuição/delta podem ser negativas).
Também bloqueia mistura de períodos e classifica observação `available` sem
valor como `incomplete_observation`. O contrato continua distinguindo zero
observado de ausência e não produz inferência causal.

Comparações baseline/current podem declarar explicitamente
`require_compatible_period=False`, pois janelas distintas são esperadas nesse
relatório; os demais gates de qualidade permanecem ativos.

`establish_baseline` agora exige `from`, `to` e `timezone` textuais não vazios
e normaliza referências/período com `strip`, mantendo o snapshot reproduzível.

## Evidência

- `python -m pytest -q tests/test_analysis_quality.py tests/test_metric_quality.py`
- Resultado esperado: suíte analítica verde, incluindo valores inválidos,
  períodos incompatíveis e observação disponível sem valor.

## Limitações e revisão

- O módulo não interpreta formato ISO nem calcula fusos; apenas exige período
  textual não vazio e compatibilidade exata entre observações.
- Nenhuma fonte externa, Amazon API ou mutação é executada.
- Valores negativos continuam permitidos neste contrato genérico; domínios de
  receita/gasto aplicam suas próprias regras mais restritivas.
