# Worker Platform — S21 — token OAuth Amazon

## Escopo

Impedir cache e envio de token OAuth com espaços periféricos.

## Implementado

- resposta OAuth com token não-string, vazio ou com whitespace periférico é
  rejeitada;
- token inválido não entra no cache do cliente;
- teste MockTransport cobre token `' token '`;
- tokens válidos permanecem sem normalização silenciosa.

## Arquivos

- `src/team_amazon/amazon_read.py`
- `tests/test_amazon_read.py`

## Verificação

- `python -m pytest tests/test_amazon_read.py -q` — 50 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_read.py` — OK.
- `git diff --check` — OK.

## Pendências

- Renovação e revogação seguem dependentes do endpoint OAuth Amazon; nenhum
  token real é usado nos testes.
