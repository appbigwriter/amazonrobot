# Worker Platform — S21 — fronteira autenticada de Product Type Definitions

## Escopo

Endurecimento do request autenticado de Product Type Definitions Amazon, sem
publicação ou mutação externa.

## Implementado

- substitui `client.get()` direto por request explícito com `send(auth=None,
  follow_redirects=False)`;
- remove `Authorization`, `Proxy-Authorization`, `Cookie` e
  `x-amz-security-token` herdados do cliente;
- preserva somente o `x-amz-access-token` emitido para a chamada de definição;
- mantém o download do schema pré-autorizado sem bearer token;
- adiciona asserts de contrato no MockTransport.

## Arquivos

- `src/team_amazon/amazon_schema.py`
- `tests/test_amazon_schema.py`

## Verificação

- `python -m pytest tests/test_amazon_schema.py -q` — 11 passed.
- `python -m pytest tests/test_amazon_schema.py tests/test_amazon_read.py tests/test_amazon_import_resumption.py tests/test_amazon_import_api.py -q` — 59 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_schema.py` — OK.
- `git diff --check` — OK.

## Pendências

- O request real continua somente leitura; o teste usa MockTransport e não
  valida credenciais reais.
- A URL de documento continua pré-autorizada e é redigida na proveniência
  persistida, sem query string assinada.
