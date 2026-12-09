# Worker Platform — S21 — registry de marketplace na capacidade Amazon

## Escopo

Evitar que status/capacidade Amazon declarem configuração efetiva para
marketplace não suportado pela registry local.

## Implementado

- `/api/integrations/status` e `/api/integrations/capabilities` consultam
  `marketplace_defaults()` antes de marcar Amazon como configurado;
- marketplace desconhecido retorna `configured=false`, cobertura indisponível
  e modo `unavailable`;
- contexto suportado continua expondo modo read-only e limites;
- teste mockado cobre marketplace desconhecido sem chamada externa.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_integration_capabilities_api.py`

## Verificação

- `python -m pytest tests/test_integration_capabilities_api.py tests/test_integration_status_api.py -q` — 10 passed.
- `python -m compileall -q src/team_amazon tests/test_integration_capabilities_api.py tests/test_integration_status_api.py` — OK.
- `git diff --check` — OK.

## Pendências

- Adicionar marketplace exige atualização explícita da registry e seus defaults;
  nenhum fallback silencioso é usado.
