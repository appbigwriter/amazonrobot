# Worker agents — Product Type Definitions read-only adapter

## Contrato e stories

- `AmazonSchemaClient` e `get_product_type_definition` chamam somente
  `GET /definitions/2020-09-01/productTypes/{productType}` com o seller e
  marketplace configurados, `productTypeVersion=LATEST`, requisitos de
  listing/enforced e locale/parentage opcionais.
- A resposta da definição é usada apenas para localizar o documento de schema.
  O download é HTTPS sem header `x-amz-access-token`, sem redirects e somente
  para hosts `amazon.com`/`*.amazon.com` ou `amazonaws.com`/`*.amazonaws.com`.
  Query strings assinadas não são persistidas na referência `source`.
- O retorno é conferido contra o `productType` solicitado e o marketplace
  configurado antes de aceitar o documento.
- Mesmo com cliente HTTP injetado, o download remove `Authorization`,
  `Cookie`, `x-amz-access-token`, `x-amz-security-token` e proxy auth; usa
  `auth=None`, timeout de 25 s, streaming e limite de 5 MiB.
- O resultado é read-only e contém `required_fields`, `schema_version`,
  `source` e o JSON `schema`; não cria defaults de categoria nem publica dados.
- Erros de token, 401/403, rate limit, URL insegura, schema ausente e payload
  inválido são códigos sanitizados com status HTTP quando aplicável. A ausência
  de acesso é explícita como `amazon_schema_missing_access`.

## Arquivos e verificação

- `src/team_amazon/amazon_schema.py`: wrapper sobre `AmazonReadClient`, com
  cache/reuso do token e cliente, validação de URL e materialização do schema.
- `tests/test_amazon_schema.py`: mock do endpoint e do documento, garante que
  OAuth/default auth não é encaminhado ao download, 403 vira missing access,
  URL insegura é bloqueada antes da rede, corpo >5 MiB é rejeitado e tipo
  inválido não faz chamada.
- `python -m pytest -q tests/test_amazon_schema.py tests/test_amazon_read.py` —
  **9 passed**.
- Regressão focada dos módulos de agentes, marketplace, recomendações,
  entrevista e orquestrador — **41 passed**.

## Fonte oficial e limites

O path, parâmetros, sellerId opcional, validade de links e semântica de
`productTypeVersion`/`parentageLevel` seguem a documentação oficial da
[referência getDefinitionsProductType](https://developer-docs.amazon.com/sp-api/reference/getdefinitionsproducttype)
e do guia [Retrieve a Product Type Definition](https://developer-docs.amazon.com/sp-api/lang-en_EN/docs/retrieve-a-product-type-definition).

O módulo não integra API/service, não persiste o resultado, não resolve `$ref`
de meta-schema e não executa qualquer mutação Amazon; a integração posterior
deve manter essas barreiras e tratar o resultado como evidência de validação.
