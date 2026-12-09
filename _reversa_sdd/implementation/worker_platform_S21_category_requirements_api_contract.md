# Worker Platform — S21 category requirements API contract

## Escopo

Contrato HTTP mockado para consulta de requisitos de categoria, ligado às
stories de catálogo/schema e integração Amazon read-only. O teste não usa
SP-API real nem credenciais reais.

## Implementação e cobertura entregue

- Resposta contextual retorna tipo de produto, campos obrigatórios,
  `schema_version`, `evidence_id` e escopo de validação.
- Contexto estrangeiro é negado pela autorização antes de chamar o serviço.
- `AmazonSchemaError` é convertido em resposta 502 sanitizada, sem expor
  status interno ou detalhes sensíveis.
- A rota registra `amazon:category-requirements` no audit trail com produto,
  versão, evidência e somente contagens de campos; o schema bruto não é
  duplicado no evento.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_category_requirements_api.py`

## Verificação

- Suite API/Amazon/schema/listing — 78 passed (contrato inicial).
- Foco após a implementação de audit — 43 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

Consulta real de Product Type Definitions permanece dependente de capacidade
SP-API autorizada; nenhuma operação de escrita foi introduzida.
