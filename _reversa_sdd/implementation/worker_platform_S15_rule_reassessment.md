# Worker Platform S15 — tarefas de reavaliação de regras

## Escopo

Fechada a pendência da S14 para US-37-04: uma nova revisão de regra agora
produz tarefas locais de reavaliação para decisões que correspondam a casos
persistidos no mesmo contexto.

## Entrega

- `create_knowledge_rule_revision` valida a revisão mais recente sob lock,
  preserva a versão anterior como `stale` e insere os tasks com
  `ON CONFLICT DO NOTHING` na mesma transação.
- O ID do task é determinístico por regra/caso; retries não duplicam tarefas e
  não sobrescrevem status existente.
- Cada tarefa exige evidência verificável antes de concluir e é atribuída a
  `operator`; nenhuma publicação, chamada Amazon ou alteração de permissão é
  realizada.
- Referências afetadas que não são UUIDs de casos permanecem em
  `affected_decisions` e não são inventadas como parents. A resposta informa
  `reassessment_task_ids` para o handoff do orquestrador.

## Testes e verificação

- `python -m pytest -q tests/test_knowledge_rules_persistence.py` — **1 passed**
  (PostgreSQL real; isolamento, revisão stale, histórico e task de
  reavaliação).
- `python -m pytest -q tests/test_rules_contract.py` — **8 passed**.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou; somente avisos de normalização LF/CRLF já
  existentes.

## Limites

Somente referências que resolvem para `cases.id` geram tasks, por segurança
referencial. Listings ou outras decisões sem caso continuam explícitos para
abertura posterior de caso pela SPEC-06; não há criação de parent artificial.
