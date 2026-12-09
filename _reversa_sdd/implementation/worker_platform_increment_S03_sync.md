# Incremento plataforma — sincronização/checkpoints

## Stories

- US-03-04 — retomar sincronização e preservar completude (parcial).

## Entrega

- `src/team_amazon/sync_service.py`: `CheckpointSync` coordena fetch →
  persistência → checkpoint; retoma `partial/failed`, deduplica SKU por página,
  só avança cursor após `persist_page`, limita páginas e preserva cursor em
  falha.
- `src/team_amazon/persistence.py`: `get_checkpoint`/`save_checkpoint` no
  schema contextual.
- `_reversa_sdd/sql/001_custom_amazonrobot.sql`: tabela `sync_checkpoints`
  com PK composta, status restrito, RLS e índices.

## Verificação

- `python -m pytest -q tests/test_sync_service.py tests/test_task_service.py tests/test_report_import.py tests/test_platform_runtime.py` → **37 passed**.
- `python -m compileall -q src/team_amazon tests` → OK.
- `tests/test_sync_checkpoint.py` contém roundtrip real de isolamento e
  preservação; a aplicação do hash de migration/roundtrip depende do smoke DB
  compartilhado e não foi repetida nesta janela.

## Restante

Integração Amazon real, persistência de páginas no endpoint e aceite de
completude com fonte oficial continuam pendentes. O cursor permanece backend
only e nunca é logado ou exposto pela camada HTTP.
