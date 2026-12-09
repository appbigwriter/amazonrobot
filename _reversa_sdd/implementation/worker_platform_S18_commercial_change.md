# Worker Platform — S18 / US-18-04 (mudança comercial controlada)

## Resultado

Adicionado o preparo server-side de alteração de preço em modo review-only. A resposta mostra antes/depois, vigência, versão/evidência de custos, margem calculada e plano de conferência. Modelo sem `valid_until` ou vencido retorna `blocked` com `revalidation_required=true`; não há publicação, alteração de listing ou mutação externa.

## Arquivos

- `src/team_amazon/economics.py`: validade opcional do modelo econômico na mesma moeda/unidade declaradas.
- `src/team_amazon/api_service.py`: `prepare_commercial_change`, verificação de versão/validade e persistência da proposta como evidência contextual.
- `src/team_amazon/api.py`: `CommercialChangePayload` e `POST /api/products/{product_id}/commercial-change`.
- `tests/test_economics_api.py`: cenário válido antes/depois e cenário vencido bloqueado.

## Verificação

- `python -m compileall -q src/team_amazon tests/test_economics_api.py` — passou.
- `python -m pytest -q tests/test_economics.py tests/test_economics_api.py` — **19 passed**.
- `git diff --check` — executado antes do commit; apenas avisos LF/CRLF do Git.

## Estado da story

`US-18-04` permanece `pending_review`: o preparo, revalidação e bloqueio de modelo vencido estão cobertos; aprovação humana efetiva e publicação externa continuam deliberadamente separadas e não executadas.
