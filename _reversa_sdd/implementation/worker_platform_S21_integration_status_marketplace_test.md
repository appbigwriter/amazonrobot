# Worker Platform — S21 — contrato de registry no status Amazon

## Escopo

Cobrir no endpoint de status o fail-closed para marketplace desconhecido.

## Implementado/validado

- fixture mockada configura credenciais que coincidem com marketplace não
  registrado;
- `/api/integrations/status` retorna HTTP 200 operacional, mas
  `amazon.configured=false`;
- teste confirma que configuração textual não equivale a capacidade validada;
- nenhuma chamada Amazon é realizada.

## Arquivos

- `tests/test_integration_status_api.py`

## Verificação

- `python -m pytest tests/test_integration_status_api.py tests/test_integration_capabilities_api.py -q` — 11 passed.
- `python -m compileall -q src/team_amazon tests/test_integration_status_api.py tests/test_integration_capabilities_api.py` — OK.
- `git diff --check` — OK.

## Pendências

- A registry continua exigindo atualização explícita para cada novo marketplace.
