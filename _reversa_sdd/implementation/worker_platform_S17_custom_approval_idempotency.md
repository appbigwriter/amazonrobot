# Worker Platform S17 — aprovação Custom: replay idempotente e CAS

## Escopo

Fechamento da revisão de aprovação Custom após o teste de revisão obsoleta (stale CAS). O comando de aprovação agora trata replay idempotente como uma operação contextual e exige os mesmos parâmetros sem reexecutar a transição de estado.

## Implementado

- `WorkerPlatform._custom_approval_replay` localiza somente evidência `operator:custom-proposal-approval` do contexto já filtrado pelo repositório.
- Replay exige mesma proposta, ator, `authorization_ref` e revisão esperada; divergência produz `idempotency_conflict`.
- O handler HTTP traduz `idempotency_conflict` para HTTP 409.
- `PostgresPersistence.list_evidences` expõe `idempotency_key` para o serviço sem alterar o escopo contextual da consulta.
- O caminho original continua usando CAS de revisão e sem mutação Amazon; replay retorna a evidência original.

## Testes e verificação

- `python -m pytest -q tests/test_custom_api.py` — 1 passed.
- `python -m pytest -q tests/test_custom_proposal_api.py` — 1 passed (PostgreSQL roundtrip).
- `python -m pytest -q tests/test_custom_api.py tests/test_custom_proposal_api.py` — 2 passed, 306 warnings.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Arquivos

- `src/team_amazon/api_service.py`
- `src/team_amazon/api.py`
- `src/team_amazon/persistence.py`
- `tests/test_custom_api.py`
- `tests/test_custom_proposal_api.py`

## Pendências

- Nenhuma migração foi necessária; `evidences.idempotency_key` já existia no schema autorizado.
- O fluxo continua deliberadamente assistido: aprovação não ativa nem publica em Amazon.
