# Worker agents — alinhamento de versão do dossiê (SPEC-14)

## Objetivo

Impedir que o histórico aceite escrita antiga após resolução factual: versão
top-level e histórico devem avançar juntos em mutações concorrentes.

## Entregas

- `src/team_amazon/product_dossier.py`: `append_history` compara versão do
  dossiê antes do histórico; resolução factual atualiza ambas as versões;
  conflitos retornam `dossier_version_conflict`.
- `tests/test_product_dossier.py`: quatorze cenários cobrindo resolução seguida
  de append atual e append stale.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-14-03 Validar fatos | reforçado | decisão factual incrementa versão compartilhada. |
| US-14-04 Histórico/plano/módulos | reforçado | evento histórico antigo não sobrescreve dossiê mais novo. |

## Verificação

```text
python -m pytest -q tests/test_product_dossier.py
14 passed in 0.09s
```

## Limites e autorização

- Nenhuma persistência, Amazon, Supabase, credencial ou fonte externa foi acessada.
- O contrato local exige que API/persistência raiz use a mesma versão em uma
  transação e mantenha autorização/escopo no servidor.
