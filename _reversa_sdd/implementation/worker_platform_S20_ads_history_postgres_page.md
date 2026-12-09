# Worker Platform S20 — página PostgreSQL do histórico Ads

## Escopo

O histórico de limited tests filtrava todas as evidências do contexto em Python. A consulta agora pagina diretamente por tipos de fase e `metadata.test_id`.

## Implementado

- `PostgresPersistence.list_evidences_metadata_page` aplica filtros explícitos de operação, conta, marketplace, `source_type` e chave/valor JSON, com `COUNT`, `LIMIT/OFFSET` e cursor.
- `WorkerPlatform.limited_test_history` usa a consulta contextual quando disponível e mantém fallback para repositórios de teste.
- Resposta inclui `total` e preserva redaction de métricas internas, escopo e `external_mutation` assistido.

## Verificação

- `python -m pytest -q tests/test_ads_limited_history_api.py tests/test_custom_api.py` — 2 passed.
- Roundtrip PostgreSQL valida fases, paginação, redaction e isolamento contextual.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

- Nenhuma migração foi necessária; a consulta usa evidências existentes.
- Não há mutação Amazon/Supabase neste fluxo.
