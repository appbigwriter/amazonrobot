# Worker Platform — S19 Custom readiness evidence scope

## Entrega

Prontidão Custom confirmada agora revalida `eligibility.evidence_refs` no contexto completo antes de registrar o resultado. Uma referência inexistente ou de outra conta retorna `evidence_scope_denied` (HTTP 403); refs de regras continuam identificadores de regra, sem serem confundidas com evidências.

## Arquivos

- `src/team_amazon/api_service.py`
- `tests/test_custom_api.py`

## Verificação

```text
python -m pytest -q tests/test_custom_api.py tests/test_custom_readiness.py tests/test_custom_flow.py tests/test_custom_proposals.py
27 passed, 196 warnings in 1.39s
python -m compileall -q src/team_amazon tests
git diff --check
```

Nenhuma ativação Amazon/Supabase foi executada.
