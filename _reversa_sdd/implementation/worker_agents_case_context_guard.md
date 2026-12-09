# Worker agents — guarda de contexto no ciclo de casos (SPEC-06 / SPEC-13)

## Objetivo

Garantir que mutações de tarefas, fundamentos, evidências, transições,
recorrências e reabertura carreguem operação, conta e marketplace completos.

## Entregas

- `src/team_amazon/case_lifecycle.py`: validação de contexto adicionada aos
  caminhos mutáveis/verification; contexto incompleto falha antes da alteração.
- `tests/test_case_lifecycle.py`: vinte e cinco cenários, incluindo marketplace
  ausente em mutações e transições.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-06-01/03 Casos e transições | reforçado | toda mutação exige escopo completo antes de versão/evidência. |
| US-13-02/04 Evidência e fechamento | reforçado | fundamentos, vínculos, transição e reabertura não operam sem contexto. |

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
25 passed in 0.10s
```

## Limites e autorização

- Nenhum banco, Amazon, Supabase, credencial ou executor externo foi acessado.
- O módulo valida presença do escopo; API/persistência raiz deve comparar o
  escopo com o token autorizado e executar checagem transacional.
