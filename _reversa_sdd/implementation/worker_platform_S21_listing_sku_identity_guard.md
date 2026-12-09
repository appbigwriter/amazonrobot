# Worker Platform — S21 — identidade SKU do listing Amazon

## Escopo

Impedir que um provider retorne listing de outro SKU e que o serviço use esse
conteúdo para requisitos ou rascunhos.

## Implementado

- `_ensure_listing_identity` exige resposta mapeável com `sku` igual ao SKU
  consultado;
- rejeita resumo não-mapeável antes de extrair ASIN;
- preserva a comparação de ASIN persistido;
- adiciona provider mockado com SKU divergente e teste de `DomainError` seguro.

## Arquivos

- `src/team_amazon/api_service.py`
- `tests/test_category_requirements_service.py`

## Verificação

- `python -m pytest tests/test_category_requirements_service.py tests/test_category_requirements_api.py -q` — 8 passed.
- `python -m compileall -q src/team_amazon tests/test_category_requirements_service.py tests/test_category_requirements_api.py` — OK.
- `git diff --check` — OK.

## Pendências

- O conector Amazon real continua somente leitura; a guarda adicional protege
  a fronteira de serviço e providers substitutos.
