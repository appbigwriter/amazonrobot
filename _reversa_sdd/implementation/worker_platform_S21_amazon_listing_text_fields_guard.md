# Worker Platform — S21 — campos textuais do listing Amazon

## Escopo

Rejeitar valores textuais vazios em issues e disponibilidade de fulfillment do
conector Listings Items.

## Implementado

- `code`, `severity` e `message` de issue exigem texto não branco;
- `attributeNames` e `enforcementActions` rejeitam itens em branco;
- `fulfillmentChannelCode` exige texto não branco;
- respostas inválidas falham antes de importação/diagnóstico;
- testes MockTransport cobrem os três grupos.

## Arquivos

- `src/team_amazon/amazon_read.py`
- `tests/test_amazon_read.py`

## Verificação

- `python -m pytest tests/test_amazon_read.py -q` — 46 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_read.py` — OK.
- `git diff --check` — OK.

## Pendências

- A lista de códigos/status oficiais continua dependente do contrato Amazon;
  este slice valida formato e conteúdo mínimo.
