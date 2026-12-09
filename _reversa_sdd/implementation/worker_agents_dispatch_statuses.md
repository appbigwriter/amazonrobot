# Worker agents — estados do plano de dispatch (SPEC-25 / SPEC-06)

## Objetivo

Distinguir fila pronta, bloqueio de dependência, verificação em andamento e
caso sem trabalho restante, evitando exibir caso concluído como bloqueado.

## Entregas

- `src/team_amazon/case_lifecycle.py`: `prepare_case_dispatch` agora retorna
  `ready`, `blocked`, `waiting_verification` ou `completed` conforme o estado
  real das tarefas; nenhuma classificação dispara execução.
- `tests/test_case_lifecycle.py`: vinte e seis cenários cobrem os quatro
  estados, ciclos e ausência de tarefas.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-25-02 Planejar tarefas/dependências | reforçado | bloqueio é separado de verificação e terminalidade. |
| US-25-04 Concluir com verificação | reforçado | caso com tarefas concluídas/verificadas aparece `completed`. |
| US-13-03 Acompanhar plano/bloqueios | reforçado | estado de tarefa em progresso pede readback, não novo dispatch. |

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
26 passed in 0.11s
```

## Limites e autorização

- Nenhum especialista, Amazon, Supabase, credencial ou executor foi acessado.
- A projeção é local; API/persistência raiz deve recalcular contra tarefas
  persistidas e autorização atual antes de qualquer despacho.
