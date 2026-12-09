# Worker Platform — S21 — campos obrigatórios em requisitos de categoria

## Escopo

Endurecer a identificação de pendências no fluxo de requisitos de categoria,
sem preencher automaticamente informação ausente.

## Implementado

- strings vazias ou compostas apenas por espaços agora são pendências;
- `None` e lista vazia continuam pendências;
- valores válidos como `0` não são confundidos com ausência;
- teste usa provider Amazon e schema mockados, com marketplace suportado;
- nenhuma chamada externa ou mutação de listing é feita.

## Arquivos

- `src/team_amazon/api_service.py`
- `tests/test_category_requirements_service.py`

## Verificação

- `python -m pytest tests/test_category_requirements_service.py tests/test_category_requirements_api.py -q` — 4 passed.
- `python -m compileall -q src/team_amazon tests/test_category_requirements_service.py tests/test_category_requirements_api.py` — OK.
- `git diff --check` — OK.

## Pendências

- Validação completa de atributos aninhados/condicionais permanece explicitamente
  fora do escopo e é indicada no aviso da resposta.
