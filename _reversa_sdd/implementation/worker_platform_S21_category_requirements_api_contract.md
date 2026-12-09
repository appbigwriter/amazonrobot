# Worker Platform — S21 category requirements API contract

## Escopo

Contrato HTTP mockado para consulta de requisitos de categoria, ligado às
stories de catálogo/schema e integração Amazon read-only. O teste não usa
SP-API real nem credenciais reais.

## Cobertura entregue

- Resposta contextual retorna tipo de produto, campos obrigatórios,
  `schema_version`, `evidence_id` e escopo de validação.
- Contexto estrangeiro é negado pela autorização antes de chamar o serviço.
- `AmazonSchemaError` é convertido em resposta 502 sanitizada, sem expor
  status interno ou detalhes sensíveis.

## Arquivos

- `tests/test_category_requirements_api.py`

## Verificação

- Suite API/Amazon/schema/listing — 78 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

Consulta real de Product Type Definitions permanece dependente de capacidade
SP-API autorizada; nenhuma operação de escrita foi introduzida.
