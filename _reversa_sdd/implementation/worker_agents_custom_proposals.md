# Worker agents — propostas Custom versionadas (SPEC-31 / SPEC-06)

## Objetivo

Fornecer ao persistence root um contrato puro para salvar propostas Custom,
revisá-las com controle otimista e aprová-las sem confundir aprovação com
ativação/enrollment.

## Entrega

`src/team_amazon/custom_proposals.py` contém:

- `create_custom_proposal`: cria registro com contexto, modelo/regra,
  especificação, revisão 1, hash determinístico e histórico;
- `revise_custom_proposal`: exige `expected_revision`, preserva histórico,
  recalcula hash e invalida aprovação anterior;
- `approve_custom_proposal`: exige estado `ready_for_review`, ator,
  `authorization_ref` e revisão exata; cria aprovação sem ativar Custom.

Os resultados são registros serializáveis para o adaptador PostgreSQL existente;
nenhum armazenamento paralelo/in-memory foi introduzido.

## Stories cobertas

| Story | Status local | Evidência |
|---|---|---|
| US-31-03 Validar economia/atendimento | preparado para persistência | proposta preserva `missing_data`, `rule_version` e `production_spec`. |
| US-31-04 Validar fluxo | implementado para revisão | somente fluxo `ready_for_review` pode ser aprovado. |
| US-06-03 Concorrência/versionamento | implementado para revisão | revisão esperada, conflito estável, histórico e hash. |
| US-07-02 Autorizar proposta | preparado para integração | aprovação exige ator/referência explícitos; ativação permanece falsa. |

## Verificação

```text
python -m pytest -q tests/test_custom_proposals.py
8 passed in 0.06s

Regressão de agentes/domínios/orquestrador:
243 passed in 0.77s
```

## Revisão e integração pendente

- Sem chamadas Amazon/Supabase, sem `.env` e sem ativação externa.
- O módulo não persiste por conta própria; root deve mapear os campos ao
  repositório PostgreSQL, aplicar escopo/RLS, auditoria e idempotency key.
- Proposta aprovada não representa adesão, pedido ou handoff executado;
  executor/reconciliação permanecem separados.
