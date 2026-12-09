# Worker agents — listagem paginada de evidências (SPEC-04)

## Objetivo

Permitir recuperação operacional de evidências por operação sem expor conteúdo
bruto, sem atravessar o escopo de outra operação e preservando os estados de
retenção (`active`, `archived`, `discarded`).

## Entregas

- `src/team_amazon/evidence.py`: `EvidenceStore.list_evidence_page` valida
  operação, cursor, limite e status; ordena por ID e retorna somente metadados,
  checksum e estado, com cursor de continuação e `external_content=False`.
- `tests/test_evidence_contracts.py`: cobertura de paginação, escopo entre
  operações, filtro de status, ausência de conteúdo e erros de limites.

## Histórias cobertas

- US-04-01: recuperar inventário de evidências no escopo da operação.
- US-04-03: paginação determinística para histórico/retention review.
- US-04-04: não retornar bytes de fontes externas nem dados de outra operação.

## Verificação

```text
python -m pytest -q tests/test_evidence_contracts.py
12 passed in 0.09s
```

## Limitações e revisão

O armazenamento permanece em memória e a listagem é um contrato de domínio;
API, persistência Postgres/Supabase e autorização de endpoint permanecem sob o
serviço proprietário. Nenhuma integração Amazon/Supabase ou credencial foi
acessada. O método não restaura nem altera evidências: archive/discard seguem
as barreiras de retenção já existentes.
