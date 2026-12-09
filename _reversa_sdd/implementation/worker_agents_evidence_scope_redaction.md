# Worker agents — redaction de evidência fora de escopo (SPEC-04)

## Objetivo

Evitar vazamento de citações, checksums ou conflitos quando a operação não
possui escopo/retention utilizável; pendência deve retornar projeção vazia.

## Entregas

- `src/team_amazon/evidence.py`: `retrieve_context` agora limpa fatos,
  citações e conflitos quando escopo é incompatível ou evidência não está
  ativa; mantém apenas motivo `evidence_scope_or_retention`.
- `tests/test_evidence_contracts.py`: nove cenários com asserções de redaction
  em conta estrangeira e arquivo arquivado.

## Verificação

```text
python -m pytest -q tests/test_evidence_contracts.py
9 passed in 0.09s
```

## Limites

Nenhum armazenamento externo, Amazon, Supabase ou credencial foi acessado;
autorização adicional deve continuar no serviço raiz.
