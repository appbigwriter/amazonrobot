# Worker Platform — S21 — marketplace no rascunho de listing

## Escopo

Aplicar o mesmo fail-closed de marketplace suportado à preparação de
rascunhos de listing, sem iniciar geração externa quando o contrato local não
é conhecido.

## Implementado

- centraliza a resolução de idioma/localidade em `_listing_language`;
- converte marketplace desconhecido em `DomainError('unsupported_marketplace')`;
- usa o helper tanto em requisitos de categoria quanto em `listing_draft`;
- adiciona teste que bloqueia geração antes de qualquer chamada OpenAI/Amazon.

## Arquivos

- `src/team_amazon/api_service.py`
- `tests/test_category_requirements_service.py`

## Verificação

- `python -m pytest tests/test_category_requirements_service.py tests/test_category_requirements_api.py -q` — 7 passed.
- `python -m compileall -q src/team_amazon tests/test_category_requirements_service.py tests/test_category_requirements_api.py` — OK.
- `git diff --check` — OK.

## Pendências

- A geração de conteúdo continua dependente de OpenAI autorizado e revisão
  humana; este slice não executa chamadas externas.
