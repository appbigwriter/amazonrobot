# Worker agents — follow-up de diagnóstico (SPEC-13 / SPEC-25)

## Objetivo

Dar continuidade a reviews inconclusivos ou aguardando dados com responsável,
próxima ação e perguntas objetivas, sem mudar o diagnóstico para resolvido.

## Entregas

- `src/team_amazon/diagnostic_review.py`
  - `prepare_diagnostic_follow_up`: exige review não resolvido, versão atual,
    owner, ação e perguntas; registra `DiagnosticFollowUpPrepared`;
  - replay da mesma chave é idempotente e preserva o plano original;
  - estado `review_resolved=False` é explícito.
- `tests/test_diagnostic_review.py`: nove cenários incluindo follow-up,
  replay, perguntas ausentes, concorrência e review resolvido.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-25-03 Resolver divergências e lacunas | reforçado | lacunas viram perguntas rastreáveis com owner/ação, sem inventar dados. |
| US-25-04 Concluir com verificação | reforçado | review resolvido não aceita follow-up como substituto de evidência. |
| US-13-03 Acompanhar plano/bloqueios | reforçado | follow-up é planejado e idempotente, sem despacho implícito. |

## Verificação

```text
python -m pytest -q tests/test_diagnostic_review.py
9 passed in 0.08s
```

## Limites e autorização

- Nenhuma Amazon, Supabase, credencial, LLM ou executor externo foi acessado.
- Perguntas são dados de trabalho, não autorização para buscar fontes nem
  alterar conta; API/persistência raiz deve aplicar contexto e autorização.
