# Verificação Amazon Catalog/Pricing

Data da verificação: 10 de dezembro de 2026.

Foi executada uma sondagem limitada, somente leitura, contra os conectores
oficiais de Catalog Items e Competitive Pricing, com as flags de leitura
habilitadas apenas no processo de verificação. Nenhuma mutação externa foi
executada.

Resultado do contexto Amazon configurado no `.env`:

- a prévia Listings Items encontrou 15 produtos com ASIN válido;
- Catalog Items retornou `observed`;
- Competitive Pricing retornou `amazon_access_denied`;
- o fluxo de sincronização persistiu uma evidência e um snapshot interno;
- o endpoint autenticado `POST /api/catalog-pricing/sync` retornou HTTP 200 e
  registrou a auditoria do fluxo;
- uma execução limitada do worker processou um ASIN do mesmo contexto,
  persistindo evidência e snapshot com os mesmos estados;
- `external_mutation` permaneceu `false`.

Conclusão: Catalog está verificado em leitura no contexto Amazon atual.
Pricing continua bloqueado por autorização/escopo da Amazon. Existem também
contextos de teste no banco com ASINs inválidos; o worker reporta `asin_invalid`
e não chama a Amazon quando encontra esses identificadores.

Nenhum token, seller ID, marketplace ID, payload ou detalhe de resposta foi
registrado neste documento.
