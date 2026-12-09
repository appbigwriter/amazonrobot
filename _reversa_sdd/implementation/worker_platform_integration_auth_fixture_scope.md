# Auditoria — escopos de autorização dos testes de integração

## Causa

`tests/test_task_http_integration.py` definia tokens de operador e reviewer, mas não declarava os três escopos (`OPERATIONS`, `ACCOUNTS`, `MARKETPLACES`) para nenhum dos papéis. `tests/test_vertical_acceptance.py` declarava somente os escopos do operador, embora também usasse o token reviewer no fluxo de aprovação.

Com autoridade fail-closed, esses fixtures dependiam de ambiente herdado e podiam produzir `403` antes de alcançar as asserções de conflito/versão.

## Correção

Os dois fixtures agora concedem explicitamente apenas a própria `scope` aos papéis usados. Nenhuma regra de produção foi relaxada e nenhum escopo adicional foi concedido.

## Verificação

```text
python -m pytest -q tests/test_task_http_integration.py tests/test_vertical_acceptance.py
2 passed
git diff --check
```

As chamadas Amazon continuam mockadas; o teste vertical usa o marketplace BR suportado pela registry local.
