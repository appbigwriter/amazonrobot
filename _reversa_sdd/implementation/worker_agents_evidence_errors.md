# Worker agents — erros estáveis no ciclo de evidência (SPEC-04)

## Objetivo

Normalizar operações de retenção para que IDs inexistentes não escapem como
exceções internas e possam ser tratados pelo serviço sem revelar detalhes.

## Entregas

- `src/team_amazon/evidence.py`: `archive` e `request_discard` retornam
  `DomainError("evidence_not_found")` para IDs ausentes.
- `tests/test_evidence_contracts.py`: oito cenários incluindo archive/discard
  desconhecidos.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-04-01/04 Anexar e gerir ativos | reforçado | ciclo de retenção tem erro estável e seguro para recurso ausente. |

## Verificação

```text
python -m pytest -q tests/test_evidence_contracts.py
8 passed in 0.11s
```

## Limites e autorização

- Nenhuma persistência externa, Amazon, Supabase ou credencial foi acessada.
- Serviço raiz deve mapear o erro para resposta autorizada e manter política de
  retenção transacional.
