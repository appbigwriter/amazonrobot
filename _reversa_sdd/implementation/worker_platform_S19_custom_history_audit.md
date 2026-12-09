# Worker Platform — S19 Custom history audit

## Entrega

`GET /api/products/{product_id}/custom/proposals/{proposal_id}/history` agora registra `custom:proposal-history` após autorização, contexto e produto serem revalidados. A auditoria inclui somente produto, quantidade de eventos e referência opaca da proposta; não copia especificação, seleção, autorização ou conteúdo de produção.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_custom_api.py`

## Verificação

```text
python -m pytest -q tests/test_custom_api.py tests/test_custom_readiness.py tests/test_custom_flow.py tests/test_custom_proposals.py
27 passed, 196 warnings in 1.19s
python -m compileall -q src/team_amazon tests
git diff --check
```

Nenhuma ativação Amazon/Supabase foi executada.
