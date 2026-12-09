# Worker Plataforma — S01

## Stories

- US-01-01..04 — sessão, contexto, papéis e revogação.
- US-02-01..04 — produto, catálogo, oferta, propostas/revisões, estados e arquivamento.

## Arquivos

- `src/team_amazon/context.py`, `contracts.py`, `models.py`.
- `src/team_amazon/ui_contracts.py` (selector com invalidação de produto).
- `tests/test_platform_runtime.py`.

## Verificação

`python -m unittest discover -s tests -p 'test_*.py' -v` → 7/7 aprovados.

Inclui acesso negativo por papel, sessão revogada, SKU duplicado e conflito
otimista de revisão/oferta.

## Decisão de runtime

O runtime de domínio é `src/team_amazon` (Python stdlib). `app/contracts` segue
como contrato compartilhado de agentes/UI; a integração futura deve adaptar os
dados serializáveis, sem replicar autorização no cliente.

## Pendências

Persistência durável, migrações/backup e adaptador HTTP permanecem para o
backend. O armazenamento atual é em memória e apropriado somente ao scaffold.
