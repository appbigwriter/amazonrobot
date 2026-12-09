# Worker agents — gate de tarefas para aprendizado (SPEC-25)

## Objetivo

Impedir que uma síntese confirmada gere aprendizado quando tarefas ainda não
foram verificadas, mesmo que o registro do caso esteja marcado como concluído.

## Entregas

- `src/team_amazon/case_learning.py`: resultado `confirmed` agora exige lista
  válida de tarefas e cada tarefa `status=completed` com `verified=True`;
  caso contrário retorna `tasks_not_verified`.
- `tests/test_case_learning.py`: seis cenários cobrindo tarefa não verificada
  e caso com todas as tarefas confirmadas.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-25-04 Concluir com verificação e aprendizado | reforçado | aprendizado só é emitido após verificação de todas as tarefas. |
| US-06-03 Exigir transições/verificação | reforçado | status do caso não substitui verificação por tarefa. |

## Verificação

```text
python -m pytest -q tests/test_case_learning.py
6 passed in 0.06s
```

## Limites e autorização

- Nenhuma Amazon, Supabase, credencial ou execução externa foi acessada.
- O gate confia no campo `verified` fornecido pelo domínio de tarefas; API raiz
  deve persistir essa verificação com evidência e autorização transacional.
