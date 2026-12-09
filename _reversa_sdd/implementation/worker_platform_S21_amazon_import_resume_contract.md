# Worker Platform — S21 — contrato de retomada do importador Amazon

## Escopo

Cobertura executável da retomada de uma sincronização interrompida, sem
chamadas Amazon reais.

## Implementado/validado

- provider mockado exige o cursor opaco salvo no checkpoint;
- estado `partial` retoma exatamente a página indicada, sem reiniciar em
  `None`;
- página final avança `items_seen` de 20 para 21 e marca `completed`;
- checkpoint final remove o cursor (`next_token=None`);
- a suíte existente continua cobrindo falha de persistência, preservação de
  cursor e identidade ASIN/SKU.

## Arquivos

- `tests/test_amazon_import_resumption.py`

## Verificação

- `python -m pytest tests/test_amazon_import_resumption.py -q` — 6 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_import_resumption.py` — OK.
- `git diff --check` — OK.

## Pendências

- O backoff/retry condicionado a quotas Amazon continua dependente da
  capacidade real e não é simulado como sucesso neste teste.
