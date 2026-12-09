# Worker Platform — S21 — método do documento Product Type Definition

## Escopo

Garantir que links de schema Amazon não anunciem método HTTP incompatível com
o download somente leitura do adaptador.

## Implementado

- rejeita `verb` declarado diferente de `GET` com
  `amazon_schema_unsafe_document_method`;
- impede o download quando o contrato anuncia `POST`, `DELETE` ou tipo inválido;
- preserva compatibilidade com respostas sem campo `verb` (o cliente continua
  usando GET);
- adiciona cobertura MockTransport parametrizada.

## Arquivos

- `src/team_amazon/amazon_schema.py`
- `tests/test_amazon_schema.py`

## Verificação

- `python -m pytest tests/test_amazon_schema.py -q` — 14 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_schema.py` — OK.
- `git diff --check` — OK.

## Pendências

- O método anunciado pela Amazon não foi validado contra endpoint real neste
  slice; chamadas externas permanecem fora do teste.
