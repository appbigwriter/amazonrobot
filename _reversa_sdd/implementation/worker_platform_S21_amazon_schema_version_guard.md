# Worker Platform — S21 — versão do schema Amazon

## Escopo

Impedir que Product Type Definitions com versão declarada vazia sejam
materializados como schema sem versão.

## Implementado

- versão textual vazia ou somente espaços agora é inválida;
- definição com `productTypeVersion` presente, mas sem versão válida, falha
  antes do download do documento;
- versões válidas continuam preservadas sem normalização silenciosa;
- teste MockTransport confirma que o documento não é baixado.

## Arquivos

- `src/team_amazon/amazon_schema.py`
- `tests/test_amazon_schema.py`

## Verificação

- `python -m pytest tests/test_amazon_schema.py -q` — 21 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_schema.py` — OK.
- `git diff --check` — OK.

## Pendências

- Compatibilidade com versões novas permanece baseada no contrato retornado pela
  Amazon e não habilita publicação.
