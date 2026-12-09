# Worker Platform — S21 — identidade ASIN/SKU na importação Amazon

## Escopo

Hardening local do fluxo de importação de listings Amazon, sem chamadas externas
em teste e sem escrita em Amazon/Supabase.

## Implementado

- valida ASIN retornado quando presente (tipo string não vazia);
- compara o ASIN retornado com o ASIN já persistido para o mesmo SKU;
- rejeita conflito com `DomainError("asin_sku_mismatch", ...)` antes de alterar o
  produto;
- preserva o checkpoint `failed` e o código de erro para retomada/diagnóstico;
- adiciona fixture de produto existente e provider mockado com ASIN conflitante.

## Arquivos

- `src/team_amazon/api_service.py`
- `tests/test_amazon_import_resumption.py`

## Verificação

- `python -m pytest tests/test_amazon_import_resumption.py -q` — 4 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_import_resumption.py` — OK.
- `git diff --check` — OK.

## Pendências

- A integração Amazon real permanece desabilitada no escopo desta fatia; o
  comportamento foi validado somente com provider mockado.
- A reconciliação de ASINs ausentes continua preservando o valor persistido;
  nenhuma publicação externa é acionada.
