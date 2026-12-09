# Worker Platform — S19 Custom proposal history

## Entrega

Adicionei a consulta autenticada:

`GET /api/products/{product_id}/custom/proposals/{proposal_id}/history`

O endpoint devolve uma linha segura por evidência de preparação, revisão, aprovação e activation-check, sempre filtrada pelo contexto completo e pelo produto. Não retorna o modelo bruto, especificação de produção, tokens ou conteúdo potencialmente sensível; inclui apenas estado, revisão, timestamp, tipo de evento, correlação e referência opaca da evidência. Produto inexistente/divergente é rejeitado antes de expor histórico.

## Arquivos

- `src/team_amazon/api.py`
- `src/team_amazon/api_service.py`
- `tests/test_custom_api.py`

## Verificação

```text
python -m pytest -q tests/test_custom_api.py tests/test_custom_proposals.py
12 passed, 190 warnings in 1.03s
python -m compileall -q src/team_amazon tests
git diff --check
```

Avisos são somente depreciações do FastAPI/Python no ambiente. Não houve mutação Amazon/Supabase nem migração.

## Pendência

A confirmação pós-ativação física continua separada e bloqueada até executor externo autorizado.
