# Verificação unificada de integrações Amazon

O endpoint autenticado `POST /api/integrations/verify` agora aceita quatro
provedores read-only: Listings Items, Catalog, Pricing e Reports. A resposta é
resumida, não contém payloads Amazon e sempre informa `external_mutation=false`.

Para repetir a sondagem de todos os provedores configurados, sem expor
credenciais ou payloads, execute:

```powershell
python scripts/verify_amazon_integrations.py
```

No contexto Amazon configurado, com o tipo de relatório explicitamente
definido, foi executada uma rodada real:

| Provedor | Resultado | Detalhe |
| --- | --- | --- |
| Listings Items | `verified` | 15 itens observados |
| Catalog | `verified` | 1 ASIN observado |
| Pricing | `failed` | `amazon_access_denied` / HTTP 403 |
| Reports | `waiting_data` | nenhum relatório concluído disponível |
| Amazon Ads | `failed` | `ads_credentials_missing` |

Última execução local do comando: Listings Items `verified` (15 itens);
Catalog `catalog_connector_not_configured`; Pricing
`pricing_connector_not_configured`; Reports `amazon_request_failed` (HTTP 400,
sem tipo de relatório configurado); Ads `ads_credentials_missing`. Nenhuma
mutação externa foi executada.

Cada chamada HTTP foi autorizada pelo contexto, auditada e, quando o backend
PostgreSQL está disponível, persiste uma evidência redigida com `evidence_id`.
Nenhuma chamada alterou dados na Amazon. Catalog/Pricing continua tendo um
endpoint de sincronização próprio quando a persistência de snapshot for
desejada.
