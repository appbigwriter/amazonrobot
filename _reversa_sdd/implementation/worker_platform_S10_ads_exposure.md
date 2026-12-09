# Worker Platform — S10 — preview de exposição Ads

## Escopo entregue

- SPEC-46 / US-46-01 e US-46-02: exposição do envelope/fórmula e estado de frescor por contrato HTTP somente-leitura.
- O servidor calcula `available_exposure` com `limit - observed_spend - reservations - pending_estimate - safety_margin`, preserva valores `Decimal` como texto e não transforma gasto desconhecido em saldo seguro.
- Moeda/período, refs duplicadas, mudança de política e gasto fora da tolerância são recusados ou marcados como bloqueio de aumento.
- `external_mutation=false` é explícito; nenhum executor, campanha ou escrita Amazon foi adicionado.

## Arquivos

- `src/team_amazon/api_service.py`: `WorkerPlatform.ads_exposure_preview`, serialização monetária segura.
- `src/team_amazon/api.py`: `AdsExposurePayload`, handler de erro e `POST /api/ads/exposure/preview`.
- `tests/test_exposure_api.py`: contrato TestClient sem banco, token/escopo, Decimal textual, frescor e refs duplicadas.

## Verificação

- `PYTHONPATH=src python -m pytest -q tests/test_exposure_api.py tests/test_exposure.py tests/test_recommendations.py`: **18 passed**.
- `PYTHONPATH=src python -m compileall -q src/team_amazon`: passou.
- `git diff --check`: passou.

## Pendências

- US-46-03/04 permanecem parciais: ainda não há modelo financeiro publicado persistido nem reconciliador contínuo de campanhas Ads.
- O endpoint recebe um snapshot/ledger fornecido pelo operador para cálculo local; não consulta nem altera provedor externo. Uma integração futura deve revalidar política, autorização, frescor e pausa antes de qualquer despacho.
