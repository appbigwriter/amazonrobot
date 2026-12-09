# Worker agents — conflitos factuais no dossiê (SPEC-14 / SPEC-28)

## Objetivo

Detectar atributos repetidos com valores divergentes sem sobrescrever fonte ou
escolher valor automaticamente; o dossiê deve carregar conflito, referências e
próxima pendência.

## Entregas

- `src/team_amazon/product_dossier.py`: `_facts` preserva todos os valores,
  emite `fact_conflicts` com índices/valores/evidências e adiciona
  `fact_conflict:<attribute>` a `missing_data`.
- `tests/test_product_dossier.py`: onze cenários incluindo conflito de peso e
  preservação das duas evidências.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-14-03 Validar fatos com comprovações | reforçado | divergência fica pendente e rastreável, sem merge silencioso. |
| US-28-02 Comparar catálogo/ficha | reforçado | valores e evidências contraditórios aparecem como conflito explícito. |

## Verificação

```text
python -m pytest -q tests/test_product_dossier.py
11 passed in 0.11s
```

## Limites e autorização

- Nenhum documento, Amazon, Supabase, credencial ou fonte externa foi acessado.
- O módulo detecta conflito, mas não decide fonte canônica; aprovação/edição e
  persistência versionada permanecem na camada raiz.
