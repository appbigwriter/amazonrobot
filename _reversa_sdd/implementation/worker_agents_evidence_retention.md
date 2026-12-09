# Worker agents — retenção e proveniência ativa (SPEC-04)

## Objetivo

Evitar que evidência arquivada/descartada continue sustentando fatos correntes
ou novos fatos, preservando pendência de retenção/escopo.

## Entregas

- `src/team_amazon/evidence.py`: fatos só aceitam proveniência `active`;
  `retrieve_context` considera citações não ativas como
  `evidence_scope_or_retention` e não retorna fato consolidado.
- `tests/test_evidence_contracts.py`: sete cenários incluindo arquivamento,
  recuperação pendente e rejeição de nova proveniência arquivada.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-04-02 Validar fatos/proveniência | reforçado | fato novo não usa evidência arquivada. |
| US-04-04 Gerir validade/ciclo de ativos | implementado para revisão | archive/discard impedem uso corrente e mantêm pendência explícita. |

## Verificação

```text
python -m pytest -q tests/test_evidence_contracts.py
7 passed in 0.12s
```

## Limites e autorização

- Nenhum arquivo externo, Amazon, Supabase ou credencial foi acessado.
- Política de retenção, restauração e persistência continuam responsabilidade do
  serviço raiz; o store local apenas aplica o estado de uso seguro.
