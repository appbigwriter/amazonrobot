# Worker agents — prova estrita em tarefas de caso (SPEC-06/SPEC-13)

## Objetivo

Estender a barreira de evidência resolvida às transições de tarefa e à
verificação independente, mantendo o modo legado disponível durante a
integração progressiva dos adapters.

## Entregas

- `src/team_amazon/case_lifecycle.py`: `update_case_task` e
  `verify_case_task` aceitam `strict_evidence=True` e exigem referências
  vinculadas, utilizáveis e no contexto correto.
- `tests/test_case_lifecycle.py`: cobertura de conclusão estrita com ID não
  vinculado, conclusão com vínculo ativo e verificação estrita confirmada.

## Histórias cobertas

- US-06-03: tarefas só podem ser concluídas/verificadas com prova resolvida no
  modo estrito.
- US-13-02: evidência vinculada sustenta hipótese e readback, sem confirmação
  por referência desconhecida.

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
29 passed in 0.13s

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
136 passed in 0.37s
```

## Limitações e autorização

`strict_evidence` permanece opt-in para compatibilidade. O serviço raiz deve
habilitá-lo nas rotas autorizadas de conclusão/verificação e persistir auditoria
do ator. Nenhuma persistência externa, credencial, Supabase ou Amazon foi usada.
