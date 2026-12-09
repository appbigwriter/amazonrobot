# Worker agents — validação de recuperação de evidências (SPEC-04)

## Objetivo

Rejeitar escopos/atributos inválidos antes de consultar fatos e citações, com
erros de domínio estáveis para a camada HTTP.

## Entregas

- `src/team_amazon/evidence.py`: `retrieve_context` valida operação, objeto e
  atributo não vazio/não textual; paginação herda o mesmo guard.
- `tests/test_evidence_contracts.py`: nove cenários incluindo entradas de
  recuperação inválidas.

## Verificação

```text
python -m pytest -q tests/test_evidence_contracts.py
9 passed in 0.17s
```

## Limites

Nenhum armazenamento externo, Amazon, Supabase ou credencial foi acessado;
autorização de token e resposta HTTP continuam na camada raiz.
