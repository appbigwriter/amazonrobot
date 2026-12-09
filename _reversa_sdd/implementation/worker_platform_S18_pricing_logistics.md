# Worker Platform — S18 / US-18-03 (preço e logística)

## Resultado

Exposta simulação review-only de preço e logística baseada na versão mais recente do modelo de custos. O serviço exige a evidência de custos dentro do contexto autorizado, compara pelo menos dois cenários de preço, exclui modalidade incompatível com produto personalizado e persiste a memória de cálculo como evidência contextual. Nenhum cenário dispara publicação, Ads ou alteração externa.

## Arquivos

- `src/team_amazon/api_service.py`: `pricing_scenarios`, vínculo à evidência econômica mais recente, validação de escopo e persistência da simulação.
- `src/team_amazon/api.py`: `PricingScenariosPayload` e `POST /api/products/{product_id}/pricing-scenarios`.
- `tests/test_economics_api.py`: contrato HTTP de comparação de dois preços, incompatibilidade logística, evidência e modo sem mutação.

## Verificação

- `python -m compileall -q src/team_amazon tests/test_economics_api.py` — passou.
- `python -m pytest -q tests/test_pricing_scenarios.py tests/test_economics_api.py` — encontrou uma falha de serialização Decimal no primeiro passe; a falha foi corrigida.
- `python -m pytest -q tests/test_economics_api.py::test_pricing_scenarios_api_compares_logistics_without_external_mutation` — **1 passed** após a correção.
- Reexecução completa de `python -m pytest -q tests/test_pricing_scenarios.py tests/test_economics_api.py` — **11 passed**.

## Estado da story

`US-18-03` permanece `pending_review`: cenários review-only, evidência e bloqueio de modalidade incompatível estão cobertos; aprovação/publicação controlada e dados logísticos de fonte externa autorizada continuam fora deste slice.

## Limites

Valores são declarados/observados, sem FX ou inferências. A resposta marca `external_mutation=false`; custo e logística não autorizam qualquer comando Amazon.
