# Worker Platform — S20 / US-16-02 (teste limitado Ads)

## Resultado

Exposto o preparo de teste limitado Ads em modo review-only. O serviço deriva aptidão, economia e inventário do produto persistido no contexto autorizado; o cliente fornece somente objetivo, segmentação, orçamento, duração e critérios de parada. Estoque desconhecido mantém o teste `pending` com `inventory_confirmation`; produto apto e modelo econômico vigente retornam `eligible_for_review`. Nenhuma reserva, campanha ou gasto é iniciado.

## Arquivos

- `src/team_amazon/api_service.py`: `prepare_limited_test`, leitura server-side do snapshot de oferta/inventário e modelo econômico vigente, validação de evidências.
- `src/team_amazon/api.py`: `LimitedTestPayload` e `POST /api/ads/limited-tests`.
- `tests/test_limited_test_api.py`: contrato HTTP para caso elegível e bloqueio de inventário desconhecido.

## Verificação

- `python -m compileall -q src/team_amazon tests/test_limited_test_api.py` — passou.
- `python -m pytest -q tests/test_limited_test.py tests/test_limited_test_api.py tests/test_exposure_api.py` — **10 passed**.
- Nenhuma migração foi necessária; nenhum conector/mutação Ads foi executado.

## Estado

`US-16-02` permanece `pending_review`: o construtor, guardrails e bloqueio de estoque estão cobertos; campanhas reais, reservas de orçamento e aprovação humana continuam fora do endpoint.
