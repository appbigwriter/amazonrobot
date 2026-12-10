# Verificação unificada de integrações Amazon

O endpoint autenticado `POST /api/integrations/verify` agora aceita quatro
provedores read-only: Listings Items, Catalog, Pricing e Reports. A resposta é
resumida, não contém payloads Amazon e sempre informa `external_mutation=false`.

Para repetir a sondagem de todos os provedores configurados, sem expor
credenciais ou payloads, execute:

```powershell
python scripts/verify_amazon_integrations.py
```

Para testar Catalog, Pricing e Reports sem alterar o `.env`, use os opt-ins
somente no processo da sondagem:

```powershell
python scripts/verify_amazon_integrations.py `
  --enable-catalog `
  --enable-pricing `
  --enable-reports `
  --report-type GET_MERCHANT_LISTINGS_ALL_DATA `
  --pretty
```

Essas opções são exclusivamente de leitura; não habilitam publicação, preço,
Ads ou qualquer outra mutação externa.

No contexto Amazon configurado, com o tipo de relatório explicitamente
definido, foi executada uma rodada real:

| Provedor | Resultado | Detalhe |
| --- | --- | --- |
| Listings Items | `verified` | 15 itens observados |
| Catalog | `verified` | 1 ASIN observado |
| Pricing | `failed` | `amazon_access_denied` / HTTP 403 |
| Reports | `waiting_data` | nenhum relatório concluído disponível |
| Amazon Ads | `failed` | `ads_credentials_missing` |

Execução padrão mais recente: Listings Items `verified` (15 itens); Catalog
`catalog_connector_not_configured`; Pricing `pricing_connector_not_configured`;
Reports `amazon_request_failed` (HTTP 400, sem tipo de relatório configurado);
Ads `ads_credentials_missing`.

Quando Reports retorna HTTP 400 sem tipo configurado, a saída agora inclui a
orientação redigida `code=report_type_required` e a variável necessária
`AMAZON_SP_API_REPORT_TYPE`, sem repetir o corpo da resposta Amazon.

Execução mais recente com os opt-ins locais acima: Listings Items `verified`
(15 itens); Catalog `verified` (1 ASIN); Pricing `amazon_access_denied` (HTTP
403); Reports `waiting_data` (nenhum relatório concluído); Ads
`ads_credentials_missing`. No caso do Pricing, a resposta redigida inclui a
orientação segura `required_roles=["Pricing"]` e recomenda revisar o papel da
aplicação, a autorização do seller e o escopo do marketplace. O resultado
confirma que Catalog está autorizado para leitura, enquanto Pricing ainda exige
a permissão correspondente na conta Amazon. Nenhuma mutação externa foi
executada em nenhuma das rodadas.

Cada chamada HTTP foi autorizada pelo contexto, auditada e, quando o backend
PostgreSQL está disponível, persiste uma evidência redigida com `evidence_id`.
Nenhuma chamada alterou dados na Amazon. Catalog/Pricing continua tendo um
endpoint de sincronização próprio quando a persistência de snapshot for
desejada.
