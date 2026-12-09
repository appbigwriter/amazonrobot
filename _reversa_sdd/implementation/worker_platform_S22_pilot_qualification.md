# Worker Platform S22 — qualificação de isolamento e release piloto

## Escopo

Fechada a fatia US-10-03/US-10-04 como gate local fail-closed, reutilizando
evidências persistidas e auditoria existentes. Não há liberação automática de
produção nem ação externa.

## Entrega

- Novo contrato `pilot_gate.qualify_pilot` exige checks explícitos de
  isolamento, acesso negativo, redaction, auditoria e restauração.
- Evidências referenciadas são comparadas com as evidências do contexto
  operation/account/marketplace; referências ausentes bloqueiam o piloto e
  ficam registradas como blocker.
- `external_actions_unknown` bloqueia release mesmo com os demais checks
  aprovados; resposta contém decisão (`pilot_allowed`/`pilot_blocked`), checks,
  blockers e `external_mutation=False`.
- API autenticada `POST /api/pilot/qualify` exige ação de aprovação, grava
  auditoria e não envia, restaura ou altera dados externos.

## Testes e verificação

- `python -m pytest -q tests/test_pilot_gate.py` — **5 passed**.
- `python -m pytest -q tests/test_pilot_qualification_api.py` — **1 passed**
  (evidência PostgreSQL, autenticação de aprovador, release permitido,
  bloqueio por restore/ação desconhecida e escopo ausente).
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou; somente avisos LF/CRLF do checkout.

## Limites

O gate registra decisão de qualificação, não substitui um ensaio operacional de
backup/restauração nem concede grants. Um resultado bloqueado deve permanecer
bloqueado até nova evidência e aprovação; ações externas continuam em modo
assistido/reconciliado.
