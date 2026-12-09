# Worker Platform — S19 Custom flow audit

## Entrega

Completei a trilha de domínio do fluxo Custom:

- `custom:proposal-prepare` registra preparação/status, produto, revisão e evidence id.
- `custom:proposal-revision` registra a revisão otimista e referência opaca.
- `custom:proposal-approve` registra decisão/revisão sem autorização ou specification bruta.
- `custom:activation-check` registra estado do handoff, revisão e correlação; nenhuma ativação é iniciada.

Os payloads de modelo, seleção, custos e produção continuam somente na evidência contextual autorizada; a auditoria de domínio não os duplica.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_custom_api.py`

## Verificação

```text
python -m pytest -q tests/test_custom_api.py tests/test_custom_readiness.py tests/test_custom_flow.py tests/test_custom_proposals.py
27 passed, 194 warnings in 1.09s
python -m compileall -q src/team_amazon tests
git diff --check
```

Nenhuma ativação Amazon/Supabase ou mutação externa foi executada.
