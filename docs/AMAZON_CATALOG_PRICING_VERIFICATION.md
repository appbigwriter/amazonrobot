# Verificação Amazon Catalog/Pricing

Data da verificação: 10 de dezembro de 2026.

Foi executada uma sondagem limitada, somente leitura, contra os conectores
oficiais de Catalog Items e Competitive Pricing, com as flags de leitura
habilitadas apenas no processo de verificação. Nenhuma mutação externa foi
executada.

Resultado do ambiente atual:

- existem 35 produtos persistidos com ASIN;
- nenhum desses ASINs possui o formato mínimo esperado pelo conector
  (todos foram persistidos como `B004RLS`, com 7 caracteres);
- a tentativa limitada retornou `amazon_request_failed` para Catalog e
  `amazon_access_denied` para Pricing;
- `external_mutation` permaneceu `false`.

Conclusão: Catalog/Pricing ainda não pode ser considerado verificado em
produção. O bloqueio primário é a qualidade do vínculo ASIN/SKU persistido;
depois da correção dos ASINs, será necessário repetir a sondagem para separar
eventuais problemas de permissão da Amazon. O worker agora reporta
`asin_invalid` e não chama a Amazon quando encontra identificadores inválidos.

Nenhum token, seller ID, marketplace ID, payload ou detalhe de resposta foi
registrado neste documento.
