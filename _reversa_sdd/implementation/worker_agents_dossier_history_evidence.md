# Worker agents — evidência no histórico do dossiê (SPEC-14)

## Objetivo

Garantir que eventos de histórico usem contexto completo e referências de
evidência válidas antes de incrementar o dossiê.

## Entregas

- `src/team_amazon/product_dossier.py`: `append_history` revalida contexto,
  rejeita refs vazias/malformadas e deduplica referências antes da versão;
  evento inválido não altera estado.
- `tests/test_product_dossier.py`: quinze cenários, incluindo evidência vazia,
  contexto incompleto e proteção de versão.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-14-03 Validar fatos/comprovações | reforçado | histórico não aceita evento sem referência bem formada. |
| US-14-04 Histórico e módulos | reforçado | contexto incompleto falha antes de mutar versão. |

## Verificação

```text
python -m pytest -q tests/test_product_dossier.py
15 passed in 0.10s
```

## Limites e autorização

- Nenhum banco, Amazon, Supabase, credencial ou fonte externa foi acessado.
- Refs ainda são IDs fornecidos; persistência raiz deve resolver existência,
  escopo e autorização da evidência em transação.
