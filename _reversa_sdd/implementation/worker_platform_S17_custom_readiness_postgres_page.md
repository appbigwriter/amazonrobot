# Worker Platform S17 — página PostgreSQL do histórico Custom readiness

## Escopo

O histórico de readiness filtrava todas as evidências do contexto em Python. A leitura agora pagina no PostgreSQL por produto e preserva apenas evidências ativas.

## Implementado

- `list_evidences_metadata_page` aceita filtro opcional de `status` além de contexto, tipos de origem e chave/valor JSON.
- `WorkerPlatform.custom_readiness_history` usa a consulta contextual bounded quando disponível e mantém fallback compatível.
- Resposta inclui `total`/`next_cursor`, redaction existente e `external_mutation` assistido.

## Verificação

- `python -m pytest -q tests/test_custom_history_api.py tests/test_custom_api.py` — 2 passed.
- Roundtrip PostgreSQL valida produto, evidência ativa, paginação, redaction e isolamento.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

- Nenhuma migração ou mutação Amazon/Supabase foi necessária.
- Fallback em memória permanece para doubles que só implementam `list_evidences`.
