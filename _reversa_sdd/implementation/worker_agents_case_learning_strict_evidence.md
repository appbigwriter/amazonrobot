# Worker agents — evidência estrita no aprendizado (SPEC-25)

## Objetivo

Evitar consolidar resultado confirmado ou aprendizado com IDs desconhecidos,
retidos ou fora do contexto do caso.

## Entregas

- `src/team_amazon/case_learning.py`: `consolidate_case_result` aceita
  `strict_evidence=True`; refs precisam estar vinculadas em estado
  `active/validated` e, quando informado, no mesmo contexto.
- `tests/test_case_learning.py`: cobertura de vínculo ativo, ID não vinculado,
  estado arquivado e escopo estrangeiro.

## Histórias cobertas

- US-25-04: aprendizado só é emitido quando resultado e evidências são
  verificáveis.
- US-13-02/US-06-03: retenção e escopo impedem consolidação indevida.

## Verificação

```text
python -m pytest -q tests/test_case_learning.py
8 passed in 0.08s

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
144 passed in 0.34s
```

## Limitações e autorização

O modo estrito é opt-in para manter compatibilidade com adapters que ainda não
resolvem links. O serviço raiz deve ativá-lo antes de persistir aprendizado e
registrar o ator. Nenhuma integração externa, credencial, Supabase ou Amazon foi
usada.
