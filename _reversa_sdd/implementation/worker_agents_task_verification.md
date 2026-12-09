# Worker agents — verificação independente de tarefas (SPEC-06 / SPEC-25)

## Objetivo

Separar execução concluída de resultado verificado: dependentes só ficam
prontos após readback confirmatório, enquanto parcial/desconhecido permanece
pendente.

## Entregas

- `src/team_amazon/case_lifecycle.py`
  - `verify_case_task`: valida `confirmed`/`partial`/`unknown`, evidência,
    critério e versão; registra `TaskVerificationRecorded`;
  - conclusão de tarefa passa a `verified=False`; dependentes aguardam
    verificação confirmada;
  - fechamento de caso exige tarefas concluídas e verificadas.
- `tests/test_case_lifecycle.py`: vinte e três cenários incluindo readback
  confirmado, parcial/desconhecido, evidência ausente, terminalidade e gate de
  fechamento.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-06-03 Exigir transições e verificação | implementado para revisão | execução não libera dependente; confirmação independente libera. |
| US-25-04 Concluir com verificação | reforçado | caso não fecha com tarefa apenas enviada/concluída localmente. |
| US-13-03 Acompanhar plano/bloqueios | reforçado | tarefas parcial/desconhecidas preservam pendência de readback. |

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
23 passed in 0.12s
```

## Limites e autorização

- Nenhum provedor, Amazon, Supabase, credencial ou ação externa foi acessado.
- Readback é fornecido pelo chamador; persistência raiz deve validar fonte,
  autorização e escopo antes de aceitar confirmação.
- `verified=True` significa somente critério observado conforme evidência, não
  sucesso comercial nem publicação externa.
