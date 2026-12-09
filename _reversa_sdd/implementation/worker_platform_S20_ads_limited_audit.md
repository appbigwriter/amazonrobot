# Worker Platform — S20 Ads limited-test audit

## Entrega

As rotas de teste limitado Ads agora registram trilha contextual por fase:

- `ads:limited-test-prepare` guarda evidence id e produto.
- `ads:limited-test-monitor` guarda evidence id e estado de stop rule/ajuste.
- `ads:limited-test-evaluate` guarda evidence id e versão da avaliação.

Nenhum budget, métrica, targeting ou payload de decisão é copiado para auditoria; todas as fases continuam assistidas e sem mutação externa.

## Arquivos

- `src/team_amazon/api.py`

## Verificação

```text
python -m pytest -q tests/test_limited_test_api.py tests/test_ads_monitoring_api.py tests/test_ads_monitoring.py tests/test_limited_test.py
21 passed, 388 warnings in 5.89s
python -m compileall -q src/team_amazon tests
git diff --check
```

Nenhuma campanha Amazon foi criada, alterada ou publicada.
