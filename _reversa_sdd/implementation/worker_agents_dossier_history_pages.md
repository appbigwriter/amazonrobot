# Worker agents — paginação do histórico do dossiê (SPEC-14 / SPEC-21)

## Objetivo

Disponibilizar histórico de produto em páginas determinísticas, com cursor,
versão, contexto e cobertura explícitos.

## Entregas

- `src/team_amazon/product_dossier.py`: `paginate_dossier_history` valida
  contexto/cursor/limite, numera sequência, retorna `next_cursor`/total e
  sinaliza histórico vazio como pendência.
- `tests/test_product_dossier.py`: dezessete cenários de duas páginas,
  sequência, limites inválidos e histórico vazio.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-14-04 Conectar histórico | reforçado | histórico de produto navegável por cursor e versão. |
| US-21-01 Consultar histórico | reforçado | cobertura local e ausência de eventos ficam explícitas. |

## Verificação

```text
python -m pytest -q tests/test_product_dossier.py
17 passed in 0.10s
```

## Limites e autorização

- Nenhum banco, Amazon, Supabase, credencial ou fonte externa foi acessado.
- A projeção pagina apenas eventos fornecidos; API raiz deve consultar histórico
  persistido/autorizado e manter cursor consistente sob concorrência.
