# Worker agents — validação dos sinais de retenção (SPEC-04)

## Objetivo

Evitar descarte causado por valores truthy não booleanos em limites de política
ou expiração. A transição continua exigindo os dois sinais explícitos.

## Entregas

- `src/team_amazon/evidence.py`: `request_discard` rejeita
  `retention_expired` e `policy_approved` que não sejam `bool`, com códigos
  estáveis `retention_expired_invalid` e `policy_approved_invalid`.
- `tests/test_evidence_contracts.py`: regressão confirma que strings/números
  não alteram o estado e que o item permanece `active`.

## Histórias cobertas

- US-04-04: descarte somente após critérios de retenção explicitamente
  satisfeitos.
- US-07-03: barreiras determinísticas antes de mutar estado protegido.

## Verificação

```text
python -m pytest -q tests/test_evidence_contracts.py tests/test_platform_runtime.py
40 passed in 0.25s

python -m pytest -q tests/test_evidence_contracts.py tests/test_onboarding_flow.py tests/test_diagnostic_review.py tests/test_case_learning.py tests/test_case_lifecycle.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
132 passed in 0.32s
```

## Limitações e autorização

O método não decide política legal nem identifica o aprovador; o serviço raiz
deve obter esses sinais de autorização e persistir a auditoria. Nenhuma
integração externa, credencial, Supabase ou mutação Amazon foi usada.
