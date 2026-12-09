# Worker agents — fechamento e reabertura auditáveis (SPEC-13 / US-13-04)

## Objetivo

Completar o ciclo de caso com comandos explícitos de fechamento e reabertura:
fechamento só ocorre durante verificação, com resumo do critério e evidência;
reabertura documenta recorrência, preserva a resolução anterior e retorna à
investigação.

## Entregas

- `src/team_amazon/case_lifecycle.py`
  - `close_case`: exige estado `verification`, tarefas concluídas, resumo e
    `evidence_refs`; registra `resolution` e evento `CaseClosed`;
  - `reopen_case`: exige caso concluído, versão atual, motivo e evidência da
    recorrência; preserva a resolução e registra `CaseReopened`;
  - `transition_case` agora exige resumo quando o destino é `completed`.
- `tests/test_case_lifecycle.py`: oito cenários incluindo fechamento,
  reabertura, recorrência sem evidência, tarefas pendentes e resumo ausente.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-13-04 Encerrar e reabrir com evidência | implementado para revisão | fechamento em verificação com critério/evidência; reabertura documentada e versionada. |
| US-06-03 Exigir transições e verificação | reforçado | conclusão exige resumo, evidência e tarefas sem pendência; versão obsoleta falha. |

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
8 passed in 0.09s
```

## Limites e autorização

- Nenhuma API Amazon, Supabase, credencial ou executor externo foi acessado.
- Eventos e estados são contratos puros; a API/persistência raiz deve gravá-los
  transacionalmente, aplicar isolamento de contexto e manter paginação/auditoria.
- Reabertura não executa correção automaticamente; somente retorna o caso para
  investigação com evidência da recorrência.
