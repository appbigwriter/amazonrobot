# Worker Platform — S21 — fronteira do provider de importação Amazon

## Escopo

Validação fail-closed da página retornada pelo provider de listings antes de
qualquer escrita de produto/evidência, usando apenas provider mockado.

## Implementado

- valida que a resposta é um mapa com até 20 itens;
- valida paginação e limita o cursor a 2.000 caracteres;
- rejeita item não-mapa, SKU vazio/longo/duplicado e resumo ausente;
- exige `marketplaceId` igual ao marketplace do contexto;
- converte respostas malformadas em `DomainError` seguro e preserva checkpoint
  `failed` com `amazon_invalid_page` antes de persistência.

## Arquivos

- `src/team_amazon/api_service.py`
- `tests/test_amazon_import_resumption.py`

## Verificação

- `python -m pytest tests/test_amazon_import_resumption.py -q` — 5 passed.
- `python -m pytest tests/test_amazon_import_resumption.py tests/test_amazon_import_api.py tests/test_integration_status_api.py tests/test_category_requirements_api.py tests/test_amazon_read.py tests/test_amazon_schema.py -q` — executar antes do commit.
- `python -m compileall -q src/team_amazon tests/test_amazon_import_resumption.py` — OK.
- `git diff --check` — OK.

## Pendências

- O provider real continua somente leitura e não é chamado nesta validação.
- Persistência/reconciliação externas permanecem dependentes do ambiente
  autorizado e dos testes PostgreSQL existentes.
