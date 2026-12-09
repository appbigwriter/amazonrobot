# Worker Platform S20 — Ads exposure history metadata

## Entrega

- O histórico de exposição preserva `snapshot_status` (`known`, `estimated` ou `exposure_unknown`), `native_limit_verified` e `containment`.
- O endpoint continua sem expor `observed_spend` ou payloads operacionais brutos.
- A trilha de auditoria registra os campos a partir do resultado calculado pelo servidor, distinguindo gasto conhecido, incerteza e teto nativo não verificado.
- Contenção segue como encaminhamento/revisão; nenhuma ação externa é executada.

## Arquivos

- `src/team_amazon/api.py`
- `src/team_amazon/api_service.py`
- `tests/test_exposure_api.py`
- `tests/test_exposure_history_api.py`

## Verificação

- `python -m pytest -q tests/test_exposure_api.py tests/test_exposure_history_api.py` — executado com sucesso.
- `python -m compileall -q src/team_amazon tests` — OK.
- `git diff --check` — OK.

## Pendências

- Fontes Ads contínuas reais e teto nativo seguem fora do escopo; os campos permanecem explícitos como verificados/não verificados e aceitam somente leituras fornecidas ao servidor.
