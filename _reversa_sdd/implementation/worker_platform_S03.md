# Worker Plataforma — S03

## Stories

- US-04-03/04 — recuperação com citações e ciclo de ativos.
- US-40-01/02 — métrica tipada, origem e comparação segura.
- US-41-01/02 — contrato de linhas/colunas e base de filtragem (componente puro).
- US-47-01/02 — validação acessível e anexos (componente puro).

## Arquivos

`evidence.py`, `metrics.py`, `components.py` e testes de ausência/conflito,
checksum, tipos e envelope.

## Verificação

`python -m unittest discover -s tests -p 'test_*.py' -v` → 17/17 aprovados.

## Pendências

Busca textual/paginação de produção, armazenamento de anexos e integração de
acessibilidade com a UI continuam dependentes do backend/UI.
