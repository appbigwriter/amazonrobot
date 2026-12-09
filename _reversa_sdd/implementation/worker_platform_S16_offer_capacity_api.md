# Worker Platform — S16 / US-18-01 (oferta e capacidade)

## Resultado

Conectado o avaliador read-only de oferta/capacidade ao produto persistido. A nova consulta HTTP usa exclusivamente o último snapshot armazenado no contexto autorizado; a região solicitada só qualifica a leitura de entrega. Estoque, capacidade produtiva, frete e promessa permanecem grandezas separadas. Sem snapshot, a resposta é `pending` e não presume entrega imediata nem estoque zero.

## Arquivos

- `src/team_amazon/api_service.py`: `WorkerPlatform.offer_readiness`, normalização contextual do snapshot e fail-closed para dados ausentes/inválidos.
- `src/team_amazon/api.py`: `GET /api/products/{product_id}/offer-readiness` com autorização server-side de leitura e região obrigatória.
- `tests/test_offer_readiness_api.py`: roundtrip HTTP com oferta observada, produto sem snapshot, valores de stock/capacidade separados e tentativa de outro contexto.

## Verificação

- `python -m compileall -q src/team_amazon tests/test_offer_readiness_api.py` — passou.
- `python -m pytest -q tests/test_offer_readiness.py tests/test_offer_readiness_api.py` — **12 passed**.
- `git diff --check` — passou (avisos de normalização LF/CRLF apenas).

## Estado da story

`US-18-01` permanece `pending_review`: o contrato persistente/API e os critérios de ausência foram demonstrados com fixture identificada, mas a coleta real de oferta/capacidade ainda depende do conector Amazon autorizado e não foi executada nesta fatia.

## Limites

Nenhuma escrita externa foi feita. O endpoint não transforma dados ausentes em disponibilidade, prazo ou capacidade presumidos; snapshots inválidos são recusados sem revelar dados de outro contexto.
