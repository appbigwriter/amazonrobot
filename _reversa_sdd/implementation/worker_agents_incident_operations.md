# Worker agents — triagem de incidentes e gate de restauração (SPEC-10 S22)

## Objetivo

Separar falha interna, fonte/conector e problema de conta, com rota e evidência
explícitas; bloquear release quando restore ou estado externo não são confiáveis.

## Entrega

`src/team_amazon/incident_operations.py` expõe:

- `triage_incident`: valida origem/severidade/data, redige resumo, roteia para
  platform/operations/integrations/account_health e mantém lacunas quando
  evidência/classificação faltam; acesso negado não reflete detalhes;
- `assess_restore_gate`: requer backup validado, restore consistente e estado
  externo conhecido; retorna gate bloqueado ou revisão elegível, sempre sem
  replay de ações.

## Stories cobertas

| Story | Status local | Evidência |
|---|---|---|
| US-10-03 Qualificar isolamento/incidentes | implementado para revisão | triagem, redaction, acesso negativo e escalonamento. |
| US-10-04 Ensaiar restauração/piloto | implementado para revisão | gate de backup/restore/estado externo e bloqueio conservador. |

## Verificação

```text
python -m pytest -q tests/test_incident_operations.py
7 passed in 0.09s

Regressão de agentes/domínios/orquestrador:
350 passed in 0.99s
```

## Limitações

Nenhum backup, restore, conector, Supabase ou Amazon foi acessado. O root deve
ligar os gates à auditoria/persistência e executar ensaio isolado real; este
contrato não restaura dados, reenvia ações nem libera piloto por conta própria.
