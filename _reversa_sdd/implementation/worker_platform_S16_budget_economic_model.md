# Worker Platform S16 — modelo econômico ligado ao envelope Ads

## Escopo

Fechada a fatia US-46-03/integração de orçamento: o envelope persistido agora
aceita uma referência explícita a modelo econômico publicado ou estimado, com
vigência, custos considerados, lacunas e fontes. O vínculo é um guardrail de
revisão; não autoriza campanha nem executa Ads.

## Entrega

- `budget_envelopes` recebeu `economic_model`, `economic_status` e
  `economic_valid_until`, com migration aditiva restrita a
  `custom_amazonrobot` e RLS já coberto pelo policy loop.
- `PostgresPersistence.link_budget_economic_model` aplica controle otimista de
  versão. Status `published` exige validade futura, custos e zero lacunas;
  modelos `estimated`/`stale` permanecem visíveis mas não liberam investimento.
- `get_budget_envelope` retorna `economic_current` e `investment_ready`, além
  da composição de gasto/reserva/exposição existente.
- API adicionada: `POST /api/budgets/{envelope_ref}/economic-model`, com
  autenticação contextual, auditoria e `external_mutation=False`.
- Cópia SQL em `src/team_amazon/migrations` e `_reversa_sdd/sql` permanece
  byte a byte idêntica.

## Testes e verificação

- `python -m pytest -q tests/test_budget_persistence.py` — **1 passed** (89,78 s;
  modelo publicado/estimado, versão, disponibilidade e ledger).
- `python -m pytest -q tests/test_budget_api.py` — **1 passed** (76,23 s;
  rota autenticada e leitura do envelope).
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.
- Migração aplicada com `python -m team_amazon.persistence migrate`; nenhum
  segredo ou DSN foi impresso.

## Limites

O modelo é uma referência persistida e não substitui a validação de aprovação,
pausa, frescor de Ads ou reconciliação externa. `investment_ready` é apenas um
indicador de dados econômicos completos e vigentes; o executor ainda precisa
revalidar orçamento e autorização no despacho.
