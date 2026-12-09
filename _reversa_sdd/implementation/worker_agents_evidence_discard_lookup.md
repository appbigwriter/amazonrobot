# Worker agents — lookup seguro antes de descarte (SPEC-04)

## Objetivo

Garantir que request de descarte valide existência antes da política de
retenção, evitando resposta `retained` ambígua para IDs desconhecidos.

## Entregas

- `src/team_amazon/evidence.py`: `request_discard` retorna
  `evidence_not_found` antes de avaliar `retention_expired`/`policy_approved`.
- `tests/test_evidence_contracts.py`: nove cenários cobrem ID desconhecido com
  política aprovada e não aprovada.

## Verificação

```text
python -m pytest -q tests/test_evidence_contracts.py
9 passed in 0.11s
```

## Limites

Nenhum armazenamento externo, Amazon, Supabase ou credencial foi acessado.
