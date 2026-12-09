# Worker agents — contratos de experimentos

## Stories atendidas

- `draft_experiment` exige hipótese, desenho (`observational`, `controlled` ou
  `native_if_available`), população, métrica, baseline, guardrails, regra de
  decisão, política de orçamento e evidências; ausência mantém `draft`.
- `authorize_start` vincula proposta aprovada e versão exata, bloqueando
  intervenção alterada ou desatualizada antes do executor.
- `monitor_guardrails` pausa por limite de custo, capacidade não confirmada ou
  proteção stale, sem tentar ação externa.
- `evaluate_experiment` preserva regras originais, referências e desvios;
  amostra insuficiente ou desenho desviado retorna `inconclusive`, sem alegação
  causal ou critério retroativo.

## Arquivos e verificação

- `src/team_amazon/experiments.py`
- `tests/test_experiments.py`: desenho pronto/draft, proposta/versionamento,
  guardrails, amostra pequena/desvio e avaliação controlada.
- `python -m pytest -q tests/test_experiments.py` — **9 passed**.
- Regressão focada dos módulos trabalhados — **161 passed**.

## Limitações

O módulo não ativa experimentos, não cria testes nativos, não consulta séries
externas e não presume significância estatística. Executor, autorização
persistente e reconciliação permanecem fora deste escopo.
