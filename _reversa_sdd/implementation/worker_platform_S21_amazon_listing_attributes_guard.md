# Worker Platform — S21 — guard de atributos do listing Amazon

## Slice

- Story relacionada: `US-47-04` — Aplicar esquema contextual de listing.
- Lacuna: o serviço aceitava `attributes` não-objeto retornado pelo provider; isso poderia gerar erro interno ao calcular pendências ou tratar o payload como fato.
- Limite: nenhum acesso Amazon real; o provider foi mockado no teste.

## Alterações

- `src/team_amazon/api_service.py`
  - `category_requirements` agora rejeita `attributes` quando o valor não é um mapping, antes de consultar o schema externo.
  - O erro público é `amazon_listing_invalid_attributes`, mantendo o fluxo fail-closed e sem preenchimento automático.
- `tests/test_category_requirements_service.py`
  - Adicionado provider mockado com atributos em formato inválido.
  - O teste confirma erro de domínio e que a consulta de schema nem chega a ser chamada.

## Verificação

```text
python -m pytest -q tests/test_category_requirements_service.py
6 passed
python -m pytest -q tests/test_category_requirements_service.py tests/test_category_requirements_api.py tests/test_amazon_schema.py
34 passed
python -m compileall -q src/team_amazon
git diff --check
```

## Pendências

Validação completa de campos condicionais/variações e armazenamento externo real continuam dependentes de schema/evidência Amazon autorizados.
