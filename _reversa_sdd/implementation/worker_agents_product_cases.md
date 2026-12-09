# Worker agents — casos vinculados ao dossiê de produto (SPEC-14 / US-14-04)

## Objetivo

Completar a navegação produto→caso: o dossiê deve mostrar situação,
responsável, próxima ação e evidências no mesmo contexto, sem esconder caso
incompleto ou de outra conta.

## Entregas

- `src/team_amazon/product_dossier.py`: parâmetro `cases` normaliza vínculos,
  exige caso/owner/next_action/status, valida contexto opcional e preserva
  `evidence_refs`; lacunas ficam em `missing_data`.
- `tests/test_product_dossier.py`: oito cenários de vínculo completo, campos
  ausentes e contexto estrangeiro.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-14-04 Conectar plano, histórico e módulos | reforçado | dossiê exibe caso, responsável, próxima ação, status e evidências. |
| US-13-03 Acompanhar plano/bloqueios | reforçado | vínculo incompleto permanece pendente, não é ocultado. |

## Verificação

```text
python -m pytest -q tests/test_product_dossier.py
8 passed in 0.06s
```

## Limites e autorização

- Nenhuma persistência, Amazon, Supabase, credencial ou API foi acessada.
- A projeção exige contexto fornecido; API raiz deve aplicar autorização real,
  filtrar casos no servidor e carregar evidências paginadas/persistidas.
