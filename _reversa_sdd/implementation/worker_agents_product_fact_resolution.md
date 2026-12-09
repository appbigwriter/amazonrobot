# Worker agents — resolução de conflito factual no dossiê (SPEC-14)

## Objetivo

Permitir decisão explícita sobre fatos divergentes sem apagar os valores
originais, exigindo justificativa, evidência participante e versão atual.

## Entregas

- `src/team_amazon/product_dossier.py`
  - dossiê agora possui `version` top-level;
  - `resolve_product_fact_conflict` registra fato selecionado, justificativa
    e evidências, preservando todos os fatos e incrementando versão;
  - versão obsoleta, índice fora do conflito e evidência não vinculada falham.
- `tests/test_product_dossier.py`: treze cenários de resolução, preservação,
  versão e evidência não vinculada.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-14-03 Validar fatos com comprovações | implementado para revisão | resolução exige evidência e não sobrescreve fato original. |
| US-14-04 Conectar plano/histórico/módulos | reforçado | dossiê mantém versão para decisões concorrentes. |

## Verificação

```text
python -m pytest -q tests/test_product_dossier.py
13 passed in 0.10s
```

## Limites e autorização

- Nenhuma Amazon, Supabase, credencial ou persistência externa foi acessada.
- A decisão é um contrato local; API raiz deve validar competência, escopo,
  retenção e transação antes de persistir/usar o fato escolhido.
