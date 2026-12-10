# Verificação real de leitura Amazon

Data da verificação: 10 de dezembro de 2026.

Foi executada uma sondagem somente leitura com as credenciais carregadas pelo
runtime atual e, em seguida, o endpoint autenticado
`POST /api/integrations/verify` para `amazon_sp_api`.

A mesma verificação pode ser repetida sem expor credenciais com:

```powershell
python scripts/verify_amazon_read.py
```

Resultado observado:

- `status`: `verified`
- `items_seen`: `15`
- `has_more`: `false`
- `external_mutation`: `false`
- auditoria `integration:verify` persistida pelo fluxo HTTP

Nenhum token, seller ID, marketplace ID ou payload retornado foi registrado
neste documento. A verificação comprova o caminho de leitura Listings Items no
ambiente atual; não comprova permissão de escrita, Reports, Catalog/Pricing,
Ads ou publicação de listing.
