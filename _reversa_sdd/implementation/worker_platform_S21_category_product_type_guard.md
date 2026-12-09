# Worker Platform — S21 — tipo de produto no requisito de categoria Amazon

## Escopo

Validar `productType` retornado pelo listing antes de consultar o schema de
Product Type Definitions.

## Implementado

- aceita somente `productType` textual e não vazio;
- remove espaços periféricos antes da consulta do schema;
- trata resumo sem tipo, tipo em branco ou tipo não textual como
  `product_type_missing` seguro;
- evita consulta ao schema com entrada inválida;
- adiciona provider mockado específico para tipo em branco.

## Arquivos

- `src/team_amazon/api_service.py`
- `tests/test_category_requirements_service.py`

## Verificação

- `python -m pytest tests/test_category_requirements_service.py tests/test_category_requirements_api.py -q` — 5 passed.
- `python -m compileall -q src/team_amazon tests/test_category_requirements_service.py tests/test_category_requirements_api.py` — OK.
- `git diff --check` — OK.

## Pendências

- A validação completa de atributos e regras condicionais continua dependente
  do schema confirmado e permanece sinalizada na resposta.
