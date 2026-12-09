# Worker agents — guarda de contexto em reviews diagnósticos (SPEC-13 / SPEC-25)

## Objetivo

Revalidar operação, conta e marketplace em toda mutação do review, evitando
que resolução de hipótese, conflito ou follow-up opere sobre contexto parcial.

## Entregas

- `src/team_amazon/diagnostic_review.py`: `resolve_hypothesis`,
  `resolve_contradiction` e `prepare_diagnostic_follow_up` agora validam
  contexto completo antes de versão/evidência.
- `tests/test_diagnostic_review.py`: dez cenários, incluindo review adulterado
  sem marketplace e falha fechada.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-13-02 Hipóteses/evidências | reforçado | resolução não opera fora do escopo completo. |
| US-25-03/04 Divergências e follow-up | reforçado | mutações de diagnóstico revalidam contexto antes de persistir decisão. |

## Verificação

```text
python -m pytest -q tests/test_diagnostic_review.py
10 passed in 0.08s
```

## Limites e autorização

- Nenhuma fonte externa, Amazon, Supabase, credencial ou API foi acessada.
- A checagem de presença de contexto complementa, mas não substitui, a
  autorização real do servidor/persistência raiz.
