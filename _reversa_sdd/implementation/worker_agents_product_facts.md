# Worker agents — fatos de produto no dossiê (SPEC-14 / US-14-03)

## Objetivo

Exibir atributos com valor, unidade, origem, status e evidência, separando
fato observado/confirmado de sugestão e mantendo lacunas explícitas.

## Entregas

- `src/team_amazon/product_dossier.py`: normalização de `facts`, estados
  controlados, evidência obrigatória para observado/confirmado/disputado e
  pendências para valor/origem faltantes.
- `tests/test_product_dossier.py`: dez cenários de fato confirmado/sugestão,
  origem/unidade, evidência ausente e status inválido.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-14-03 Validar fatos com comprovações | implementado para revisão | fato confirmado preserva evidência; sugestão não é promovida a fato. |
| US-14-04 Conectar plano/histórico/módulos | reforçado | dossiê agrega fatos junto a casos e módulos sem inventar valores. |

## Verificação

```text
python -m pytest -q tests/test_product_dossier.py
10 passed in 0.09s
```

## Limites e autorização

- Nenhum documento, Amazon, Supabase, credencial ou fonte externa foi acessado.
- O contrato preserva origem fornecida, mas validação oficial/documental,
  autorização de edição e persistência continuam na camada raiz.
