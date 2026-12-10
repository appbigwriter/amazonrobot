# Verificação Amazon Ads

Data da verificação: 10 de dezembro de 2026.

Foi executada uma chamada limitada e somente leitura ao conector de campanhas
da Amazon Ads. Nenhuma campanha foi criada, alterada ou pausada.

Resultado observado no ambiente atual:

- `status`: `ads_credentials_missing`;
- `external_mutation`: `false`;
- não houve chamada de listagem de campanhas porque o cofre/runtime não
  apresentou o conjunto completo de credenciais Ads exigido pelo conector.

Conclusão: Amazon Ads permanece pendente de configuração de
`AMAZON_ADS_CLIENT_ID`, `AMAZON_ADS_CLIENT_SECRET`,
`AMAZON_ADS_REFRESH_TOKEN` e `AMAZON_ADS_PROFILE_ID` no serviço que executa o
worker. A ausência dessas credenciais não deve ser resolvida habilitando
escrita; a próxima validação deve repetir primeiro a leitura de campanhas.

Nenhum valor de segredo, identificador de perfil ou payload foi registrado.
