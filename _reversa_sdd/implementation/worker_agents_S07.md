# Worker agents — S07

Stories: US-26-01..04 (runtime). Implementadas em `app/agents/runtime.py` e `app/contracts/models.py`; `ToolGateway` bloqueia allowlist/escopo/ação sem autorização, `SessionExecutor` limita passos/custo e pausa. Evidência: `tests/agents/test_runtime.py`, `pytest -q` (22 passed). Limitação: execução é local; nenhuma chamada externa.

