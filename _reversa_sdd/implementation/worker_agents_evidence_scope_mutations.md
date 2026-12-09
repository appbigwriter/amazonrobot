# Worker agents — escopo nas mutações de retenção (SPEC-04/SPEC-42)

## Objetivo

Impedir que uma integração reutilize um identificador de evidência fora da
operação correta ao arquivar ou descartar. O contrato legado continua aceito,
mas chamadas novas podem exigir `operation_id` explicitamente.

## Entregas

- `src/team_amazon/evidence.py`: `archive` e `request_discard` aceitam
  `operation_id` opcional; quando fornecido, validam o escopo antes de alterar
  estado e retornam `evidence_scope_denied` para operação estrangeira.
- `tests/test_evidence_contracts.py`: cobertura de recusa sem mudança de
  estado, mutação com escopo correto e IDs de operação inválidos.

## Histórias cobertas

- US-04-04: retenção e lifecycle não atravessam contexto.
- US-07-01/US-39-01: mutações determinísticas respeitam escopo autorizado.
- PRD-RF-39/42: preservar contexto e origem verificável durante recuperação.

## Verificação

```text
python -m pytest -q tests/test_evidence_contracts.py tests/test_platform_runtime.py
39 passed in 0.19s

python -m pytest -q tests/test_evidence_contracts.py tests/test_onboarding_flow.py tests/test_diagnostic_review.py tests/test_case_learning.py tests/test_case_lifecycle.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
131 passed in 0.31s
```

## Limitações e autorização

O parâmetro opcional preserva compatibilidade com consumidores locais antigos;
serviços novos devem sempre fornecê-lo após validar a autorização do contexto.
O módulo não implementa autorização de papel, persistência transacional ou
integrações externas. Nenhum segredo, Supabase ou Amazon foi acessado.
