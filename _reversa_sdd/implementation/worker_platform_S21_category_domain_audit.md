# Worker Platform — S21 — auditoria de falhas de categoria Amazon

## Escopo

Auditar falhas de domínio produzidas pela validação do listing no endpoint de
requisitos de categoria.

## Implementado

- rota `GET /api/products/{product_id}/requirements` agora audita também
  `DomainError` com resultado `failed`;
- código passa pela mesma sanitização dos erros de connector;
- resposta mantém o status de domínio (por exemplo, 400 para identidade
  incompatível);
- teste mockado cobre falha de identidade sem chamada externa.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_category_requirements_api.py`

## Verificação

- `python -m pytest tests/test_category_requirements_api.py tests/test_category_requirements_service.py -q` — 9 passed.
- `python -m compileall -q src/team_amazon tests/test_category_requirements_api.py tests/test_category_requirements_service.py` — OK.
- `git diff --check` — OK.

## Pendências

- A auditoria registra códigos seguros; detalhes de credenciais e mensagens
  externas continuam fora do evento.
