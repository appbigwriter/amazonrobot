# Worker agents — timeline paginada de caso (SPEC-13 / SPEC-21)

## Objetivo

Expor os eventos locais do caso em páginas determinísticas, com contexto
validado, cursor limitado e cobertura explícita quando não há eventos.

## Entregas

- `src/team_amazon/case_lifecycle.py`
  - `paginate_case_timeline`: valida contexto/cursor/limite, preserva ordem de
    correlação, numera sequências e retorna `next_cursor`/`total`;
  - timeline vazia retorna `missing_data=timeline_events`, não sucesso fictício.
- `tests/test_case_lifecycle.py`: dezenove cenários, incluindo duas páginas,
  sequência, cursor/limite inválidos, eventos malformados e timeline vazia.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-13-03 Acompanhar plano e bloqueios | reforçado | eventos de tarefa/caso são navegáveis por cursor, mantendo contexto. |
| US-21-01 Consultar histórico de trabalho | implementado para revisão | projeção local informa cobertura e ausência de eventos sem inventar histórico. |

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
19 passed in 0.11s
```

## Limites e autorização

- Nenhum banco, Amazon, Supabase, credencial ou executor externo foi acessado.
- A função pagina apenas eventos fornecidos na sessão; API/persistência raiz
  deve consultar histórico autorizado, aplicar escopo servidor e ordenar por
  identificador/correlação persistidos.
