# Worker Platform S20 — monitoramento contínuo de exposição Ads

## Escopo

Fechada a fatia US-46-04 no ledger interno: leituras de gasto observado,
exposição pendente e frescor agora são persistidas com política explícita de
tolerância. O comportamento não consulta nem muta Ads externo.

## Entrega

- `budget_envelopes` recebeu `observed_spend_at`,
  `observed_spend_status`, `spend_tolerance_seconds`,
  `native_limit_verified` e `containment_action`, com migration aditiva
  estritamente em `custom_amazonrobot`.
- `PostgresPersistence.update_budget_observation` usa versão otimista e
  preserva gasto desconhecido sem convertê-lo em zero.
- `get_budget_envelope` calcula `monitoring_status` (`current`, `stale`,
  `unknown`), idade da leitura, `increase_blocked`, contenção e exposição
  disponível. Em estado stale/unknown, saldo seguro fica nulo; o valor bruto
  permanece somente como composição diagnóstica.
- API adicionada:
  `PUT /api/budgets/{envelope_ref}/observation`, autenticada, auditada e com
  `external_mutation=False`.
- Migrations empacotada/espelho permanecem byte a byte idênticas.

## Testes e verificação

- `python -m pytest -q tests/test_budget_persistence.py` — **1 passed**
  (103,25 s; leitura current/stale, bloqueio e versão).
- `python -m pytest -q tests/test_budget_api.py` — **1 passed** (103,97 s;
  rota contextual e leitura stale).
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou; apenas avisos LF/CRLF existentes.
- Migration aplicada via `python -m team_amazon.persistence migrate`, sem
  expor DSN/segredos.

## Limites

`native_limit_verified` informa qualidade da fonte, mas não promete teto
absoluto. Contenção é somente um encaminhamento textual/persistido; qualquer
pausa ou alteração de campanha ainda depende de aprovação, pausa/fencing e
reconciliação do executor.
