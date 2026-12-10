# Prévia de reconciliação Listings Items

O endpoint autenticado `POST /api/amazon/import/preview` consulta uma página do
Listings Items e retorna somente contagens e conflitos SKU/ASIN. Ele não grava
produtos, não avança checkpoint e não executa mutação externa (`external_mutation`
é sempre `false`).

A prévia respeita o cursor salvo quando há uma importação parcial, aceita
`restart=true` para consultar a primeira página e limita conflitos retornados a
50 itens. O dashboard de Produtos expõe a ação **Pré-visualizar reconciliação**
antes da importação.

Evidências automatizadas:

- `tests/test_amazon_import_resumption.py::test_import_preview_reports_conflict_without_persisting`
- `tests/test_amazon_import_api.py::test_amazon_import_preview_is_read_only_and_audited`

Isso não substitui a aprovação operacional para persistir a página; a ação de
importação continua separada e protegida por autorização de importação.
