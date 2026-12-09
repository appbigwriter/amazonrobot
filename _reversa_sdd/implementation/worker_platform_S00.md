# Worker Plataforma — S00

## Stories

- US-03-01 — matriz de viabilidade para catálogo, métricas e publicação.

## Arquivos

- `src/team_amazon/viability.py`: `Capability`, `ViabilityMatrix` e `MockConnector`.
- `docs/ADR-001-runtime.md`: decisão de runtime offline e modo assistido.

## Verificação

Comando: `python -m unittest discover -s tests -p 'test_*.py' -v`

Resultado: 7 testes aprovados. O cenário negativo comprova que uma capacidade
não validada não habilita escrita (`can_write=False`).

## Pendências

Validação de acesso oficial, escopos e método de verificação dependem de
credenciais/documentação aprovadas. Nenhuma integração Amazon real foi tentada.
