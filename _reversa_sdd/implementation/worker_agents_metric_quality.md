# Worker agents — quality-aware metrics

## Stories atendidas

- `MetricObservation` preserva valor zero, ausência, `stale`, `partial`,
  `estimated` e `not_calculable`, junto de escopo, período, moeda e evidências.
- `derive_metric` fornece fórmulas determinísticas para ACoS, ROAS, CTR, CPC,
  conversion rate e TACoS; denominador zero retorna `not_calculable` sem
  apagar o numerador.
- Moeda e escopo incompatíveis bloqueiam o resultado; fontes stale/partial
  não são apresentadas como atuais; inputs estimados propagam `estimated`.
- `compare_metric` preserva referências e impede comparação de métricas,
  escopos ou moedas diferentes. Não há atribuição causal automática.

## Arquivos e verificação

- `src/team_amazon/metric_quality.py`
- `tests/test_metric_quality.py`: fórmulas, zero versus ausência, denominador
  zero, qualidade de fonte, moeda/escopo, comparação e contrato de observação.
- `python -m pytest -q tests/test_metric_quality.py` — **12 passed**.
- Regressão focada dos módulos trabalhados — **108 passed**.

## Limitações

O módulo é determinístico e in-memory; não consulta séries Amazon, não estima
volume de busca e não declara causalidade ou sucesso comercial. Persistência e
autorização de consulta permanecem responsabilidade do serviço chamador.
