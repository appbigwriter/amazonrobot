# Worker Platform — S21 — matriz de capacidades Amazon

## Escopo

Expor a cobertura efetiva do conector Amazon em modo somente leitura, sem
chamada externa, com limites e alternativa assistida explícitos.

## Implementado

- adiciona `GET /api/integrations/capabilities` contextualizado;
- informa provider, objeto, conta/marketplace, modo de leitura, escrita não
  suportada, verificação somente de configuração e limites (`20` itens/página,
  `20` páginas por chamada);
- marca capacidade como indisponível quando as credenciais configuradas
  pertencem a outro contexto;
- declara `assisted_import` como alternativa sem afirmar cobertura externa;
- audita somente metadados seguros e mantém `external_mutation=false`;
- rejeita contexto estrangeiro antes de ler ou auditar.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_integration_capabilities_api.py`

## Verificação

- `python -m pytest tests/test_integration_capabilities_api.py tests/test_integration_status_api.py -q` — 9 passed.
- `python -m compileall -q src/team_amazon tests/test_integration_capabilities_api.py tests/test_integration_status_api.py` — OK.
- `git diff --check` — OK.

## Pendências

- A capacidade é verificada contra configuração local; conexão Amazon real,
  permissões oficiais e escrita continuam deliberadamente não habilitadas.
