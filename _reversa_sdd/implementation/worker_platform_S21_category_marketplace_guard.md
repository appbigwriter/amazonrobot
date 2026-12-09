# Worker Platform — S21 — marketplace no fluxo de requisitos Amazon

## Escopo

Mapear marketplace não suportado para erro de domínio seguro antes de
consultar Product Type Definitions.

## Implementado

- captura `UnknownMarketplace` da resolução de idioma/localidade;
- retorna `DomainError('unsupported_marketplace', ...)` em vez de propagar
  `ValueError` e produzir erro HTTP genérico;
- mantém o fail-closed da registry de marketplaces;
- adiciona teste com marketplace sintético não registrado e provider mockado.

## Arquivos

- `src/team_amazon/api_service.py`
- `tests/test_category_requirements_service.py`

## Verificação

- `python -m pytest tests/test_category_requirements_service.py tests/test_category_requirements_api.py -q` — 6 passed.
- `python -m compileall -q src/team_amazon tests/test_category_requirements_service.py tests/test_category_requirements_api.py` — OK.
- `git diff --check` — OK.

## Pendências

- A lista de marketplaces suportados continua uma registry local; novos
  marketplaces exigem decisão e contrato explícitos.
