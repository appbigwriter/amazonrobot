# Worker agents — medição, baseline e atribuição

## Stories atendidas

- `assess_series_quality` exige fonte, escopo, período, observação e
  referências; diferencia zero observado, ausência, não calculável, stale e
  parcial, bloqueando moeda/escopo incompatíveis.
- `establish_baseline` fixa período, timezone, métricas, eventos e referência
  versionada; histórico insuficiente retorna `inconclusive`.
- `evaluate_change` preserva efeito observado, delta, confounders e
  evidências; mudanças simultâneas, valores ausentes, moeda ou escopo
  incompatíveis não recebem atribuição causal.

## Arquivos e verificação

- `src/team_amazon/analysis_quality.py`
- `tests/test_analysis_quality.py`: qualidade/zero, lacunas/stale, mistura de
  moeda/escopo, baseline sem histórico e comparação com confounders.
- `python -m pytest -q tests/test_analysis_quality.py` — **7 passed**.
- Regressão focada dos módulos trabalhados — **175 passed**.

## Limitações

O módulo não executa inferência estatística/causal, não consulta séries reais e
não inventa exposição orgânica. Persistência, filtros autorizados e análise
estatística adequada continuam responsabilidade do serviço analítico.
