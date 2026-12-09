# Worker agents — follow-up de recorrência (SPEC-06 / SPEC-25)

## Objetivo

Dar continuidade segura a uma recorrência: registrar responsável e próxima
ação como envelope planejado, sem reabrir o caso ou criar execução implícita.

## Entregas

- `src/team_amazon/case_lifecycle.py`
  - `prepare_recurrence_follow_up`: exige recorrência existente, responsável,
    ação e versão; registra `RecurrenceFollowUpPrepared`;
  - replay do mesmo follow-up é idempotente e preserva a primeira decisão;
  - estado do caso permanece inalterado (`case_reopened=False`).
- `tests/test_case_lifecycle.py`: dezessete cenários, incluindo preparação,
  replay, chave ausente e versão concorrente, além do ciclo anterior.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-06-04 Priorizar e tratar recorrência | reforçado | recorrência recebe próxima ação/owner sem duplicar execução. |
| US-25-04 Concluir com verificação e aprendizado | reforçado | resultado recorrente pode aguardar follow-up sem ser declarado resolvido novamente. |

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
17 passed in 0.12s
```

## Limites e autorização

- Nenhuma Amazon, Supabase, credencial ou executor foi acessado.
- Follow-up é apenas planejamento local; integração raiz persiste, autoriza e
  converte em tarefa somente após decisão explícita.
