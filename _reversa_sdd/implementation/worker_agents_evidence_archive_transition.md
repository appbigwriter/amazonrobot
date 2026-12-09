# Worker agents — transição segura archive/discard (SPEC-04)

## Objetivo

Evitar reativação acidental de evidência descartada e tornar archive repetido
idempotente.

## Entregas

- `src/team_amazon/evidence.py`: archive de item já arquivado retorna o mesmo
  item; archive de item descartado retorna `evidence_discarded`.
- `tests/test_evidence_contracts.py`: dez cenários cobrem idempotência e
  tentativa de reativação após descarte.

## Verificação

```text
python -m pytest -q tests/test_evidence_contracts.py
10 passed in 0.34s
```

## Limites

Nenhum armazenamento externo, Amazon, Supabase ou credencial foi acessado;
restauração exige política/fluxo administrativo separado.
