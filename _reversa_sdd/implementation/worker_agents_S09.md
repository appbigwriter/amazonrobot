# Worker agents — S09

Stories de especialistas iniciais (US-27-01/02, US-28-01/02, US-35-01). `AccountHealthAgent`, `CatalogAgent` e `IntelligenceAgent` aceitam somente contexto explícito, preservam referências e retornam `waiting_data` para cobertura ausente. Evidência: `tests/agents/test_specialists.py`. Sem APIs Amazon presumidas.

