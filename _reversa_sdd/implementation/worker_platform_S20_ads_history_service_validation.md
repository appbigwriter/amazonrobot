# Worker Platform S20 — validação de limites do histórico Ads

## Escopo

Garantir que chamadas diretas ao serviço de histórico Ads tenham o mesmo contrato bounded da rota HTTP.

## Implementado

- `WorkerPlatform.ads_exposure_history` rejeita limites fora de 1–100 e cursor vazio antes de chamar o repositório.
- Cursor não é interpretado pelo serviço; tokens opaque continuam responsabilidade do repositório contextual.

## Verificação

- `python -m pytest -q tests/test_exposure_api.py tests/test_exposure_history_api.py` — 3 passed.
- Cobertura inclui paginação, isolamento, cursor inválido HTTP e validação direta do serviço.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

- Nenhuma migração ou mutação Amazon/Supabase foi necessária.
