# Worker agents — plano de despacho local (SPEC-25 / SPEC-06)

## Objetivo

Projetar a próxima fila de tarefas sem executar especialistas: tarefas prontas
ficam separadas de bloqueios, ciclos impedem despacho e ausência de tarefas
permanece aguardando dados.

## Entregas

- `src/team_amazon/case_lifecycle.py`
  - `prepare_case_dispatch`: valida DAG, retorna IDs dispatchable/bloqueados,
    dependências pendentes e `authorization_required`;
  - plano é somente-leitura e marca `external_mutation=not_executed`.
- `tests/test_case_lifecycle.py`: vinte e um cenários incluindo fila pronta,
  bloqueio, ausência de tarefas, ciclo e tarefa em progresso.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-25-02 Planejar tarefas e dependências | reforçado | DAG vira plano determinístico; ciclos e dependências impedem despacho. |
| US-25-04 Concluir com verificação | reforçado | tarefa em progresso não é tratada como novo trabalho pronto. |
| US-13-03 Acompanhar plano/bloqueios | reforçado | bloqueios carregam IDs e motivo explícito. |

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
21 passed in 0.12s
```

## Limites e autorização

- Nenhum especialista, Amazon, Supabase, credencial ou executor foi acessado.
- A integração raiz deve recalcular o plano com dados persistidos e autorização
  vigente antes de despachar; `ready` não equivale a execução aprovada.
