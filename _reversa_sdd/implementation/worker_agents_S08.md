# Worker agents — S08

Stories: US-25-01/02. `app/orchestrator/core.py` faz triagem contextual, deduplicação, plano versionado e validação DAG. Ciclo, contexto ausente e repetição têm testes negativos em `tests/test_orchestrator.py`. Propostas não executam ações e exigem autorização. Limitação: memória/conectores são in-memory/assistidos.

