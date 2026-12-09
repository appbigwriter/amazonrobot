# Worker Platform S17 — página PostgreSQL do histórico de proposta Custom

## Escopo

O histórico de proposta Custom ainda carregava todas as evidências antes de filtrar o `proposal_id`. A leitura agora é paginada no banco, incluindo eventos de activation-check.

## Implementado

- `PostgresPersistence.list_custom_proposal_evidences_page` filtra contexto, quatro tipos de evento e `proposal_id` aninhado (`metadata.proposal`) ou direto (`metadata.proposal_id`).
- `WorkerPlatform.custom_proposal_history` usa a página contextual quando disponível e mantém fallback dos doubles.
- Redaction, validação de produto e resposta `total`/`next_cursor` permanecem preservados.

## Verificação

- `python -m pytest -q tests/test_custom_api.py tests/test_custom_proposal_api.py` — 2 passed.
- Roundtrip PostgreSQL valida prepare, revisão, aprovação, replay idempotente e histórico isolado.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

- Nenhuma migração ou mutação Amazon/Supabase foi necessária.
- Fallback em memória permanece para repositórios sem o método paginado.
