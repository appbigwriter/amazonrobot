# Worker Plataforma — S02

## Stories

- US-09-01 — contrato de shell e rotas contextuais.
- US-10-01 — arquitetura, auditoria básica, segredos saneados e limites.
- US-39-01..02 — seletor com troca confirmada e invalidação de seleção.
- US-03-02..04 — conexão simulada, prévia, idempotência e retomada.
- US-04-01..02 — anexos classificados, checksum e conflitos de fatos.

## Arquivos

`src/team_amazon/ui_contracts.py`, `security.py`, `integrations.py`,
`evidence.py`, `viability.py`; testes em `tests/test_platform_runtime.py`.

## Verificação

`python -m unittest discover -s tests -p 'test_*.py' -v` → 7/7 aprovados.

## Pendências

Conector oficial, armazenamento de segredos, banco transacional e política de
retenção exigem decisão de ambiente. O modo demonstrado continua assistido e
não habilita escrita externa.
