# Worker agents — validação de IDs de evidência (SPEC-04)

## Objetivo

Impedir que archive/discard com ID vazio ou não textual escape como erro interno
ou acesse coleção com tipo inesperado.

## Entregas

- `src/team_amazon/evidence.py`: IDs inválidos retornam
  `DomainError("evidence_id_invalid")`; IDs ausentes continuam
  `evidence_not_found`.
- `tests/test_evidence_contracts.py`: oito cenários incluindo tipos vazios e
  não textuais.

## Verificação

```text
python -m pytest -q tests/test_evidence_contracts.py
8 passed in 0.12s
```

## Limites

Nenhum armazenamento externo, Amazon, Supabase ou credencial foi acessado.
