# Worker Plataforma — S04

## Stories

- US-05-01..04 — dicionário e cálculo de métricas com ausência, divisão por
  zero, moeda e rastreabilidade.
- US-06-01..04 — casos, tarefas, dependências acíclicas, transições e
  verificação.
- US-07-01..04 — ledger de orçamento e preparação com revisão aprovada.
- US-08-01..04 — despacho assistido, idempotência e reconciliação desconhecida.
- US-10-02 — auditoria correlacionável, saneamento e limite de loop.

## Verificação

`python -m unittest discover -s tests -p 'test_*.py' -v` → 17/17 aprovados.

`python -m pytest -q` → 27/27 aprovados no repositório.

## Pendências

Execução externa, confirmação do conector, persistência transacional e
reconciliação com APIs reais não são alegadas; qualquer piloto real permanece
bloqueado até evidência de capacidade e política aprovada.
