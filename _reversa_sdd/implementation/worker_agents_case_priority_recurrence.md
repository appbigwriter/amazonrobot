# Worker agents — prioridade e recorrência de tarefas (SPEC-06 / US-06-04)

## Objetivo

Priorizar trabalho com entradas limitadas e auditáveis, além de registrar
recorrência sem criar execução duplicada ou reabrir caso automaticamente.

## Entregas

- `src/team_amazon/case_lifecycle.py`
  - `prioritize_case_task`: valida números finitos em `[0,1]`, calcula score
    ponderado, guarda entradas e evento `TaskPrioritized`;
  - `record_case_recurrence`: exige motivo/evidência, usa chave idempotente,
    preserva o estado do caso e registra `CaseRecurrenceRecorded`;
  - casos terminais, versões obsoletas e recorrência sem evidência falham fechado.
- `tests/test_case_lifecycle.py`: quinze cenários de score/NaN, recorrência,
  idempotência e ausência de reabertura automática.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-06-04 Priorizar e tratar recorrência | implementado para revisão | score reproduzível e recorrência deduplicada por chave/evidência. |
| US-13-03 Acompanhar plano e bloqueios | reforçado | priorização não ignora estado terminal nem dispara execução. |

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
15 passed in 0.10s
```

## Limites e autorização

- Nenhum executor, Amazon, Supabase, credencial ou ação externa foi acessado.
- Pesos atuais são contrato local; integração raiz deve persistir configuração,
  ator, correlação e versão, aplicando autorização no servidor.
- Recorrência registrada não reabre caso nem cria tarefa automaticamente; exige
  decisão posterior com evidência e escopo.
