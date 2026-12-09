# Worker Platform S21 — Ads exposure persisted preview

## Entrega

- O preview de exposição aceita opcionalmente um envelope persistido e período completo.
- Nesse modo, limite, gasto, reserva agregada, estimativa pendente, margem, política, frescor e verificação nativa vêm do envelope contextual; entradas conflitantes do cliente são ignoradas.
- A resposta identifica `source=persisted_envelope` e mantém somente metadados seguros do envelope.
- Auditoria registra a origem sem valores financeiros; o modo legado permanece explícito como `operator_input`.

## Arquivos

- `src/team_amazon/api.py`
- `src/team_amazon/api_service.py`
- `tests/test_exposure_api.py`

## Verificação

- `python -m pytest -q tests/test_exposure_api.py tests/test_exposure_history_api.py` — executado com sucesso.
- `python -m compileall -q src/team_amazon tests` — OK.
- `git diff --check` — OK.

## Pendências

- A atualização do envelope continua dependendo de leitura econômica autorizada; nenhuma campanha Ads real é modificada.
