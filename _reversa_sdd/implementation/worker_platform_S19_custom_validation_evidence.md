# Worker Platform — S19 Custom validation evidence

## Entrega

Endureci a preparação de propostas Custom: `costs_validated=true` exige `cost_evidence_refs` e `logistics_validated=true` exige `logistics_evidence_refs`; todas as referências são verificadas contra evidências do contexto autorizado antes de compor a proposta. Referências ausentes ou de outra conta falham closed (`custom_validation_evidence_required`/`evidence_scope_denied`). As refs são preservadas na evidência do dossiê, não em auditoria bruta.

## Arquivos

- `src/team_amazon/api.py`
- `src/team_amazon/api_service.py`
- `tests/test_custom_api.py`

## Verificação

```text
python -m pytest -q tests/test_custom_api.py tests/test_custom_readiness.py tests/test_custom_flow.py tests/test_custom_proposals.py
27 passed, 196 warnings in 1.02s
python -m compileall -q src/team_amazon tests
git diff --check
```

Nenhuma ativação Amazon/Supabase foi executada.
