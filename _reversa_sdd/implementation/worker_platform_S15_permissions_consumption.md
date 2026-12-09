# Worker Platform — S15 / US-19-03 (permissões e consumo)

## Resultado

Entregue a fatia persistente de consumo atribuível para IA/ferramentas, sem misturar o ledger de Ads. O custo `unknown` permanece `NULL` e é exposto como indisponível (`cost_available=false`); nunca é convertido para zero/gratuito. Todas as leituras e escritas exigem `operation_id/account_id/marketplace_id`, com filtros explícitos além de RLS.

## Arquivos

- `src/team_amazon/migrations/001_custom_amazonrobot.sql`
- `_reversa_sdd/sql/001_custom_amazonrobot.sql` (mantido byte-a-byte idêntico)
- `src/team_amazon/persistence.py`: `record_usage` e `list_usage`, idempotência contextual, agregação fail-closed e domínio `ai` separado de Ads.
- `src/team_amazon/api_service.py`: wrappers do repositório.
- `src/team_amazon/api.py`: `UsagePayload`, `POST /api/usage` e `GET /api/usage`.
- `tests/test_usage_consumption.py`: roundtrip PostgreSQL, isolamento, conflito de payload/chave, custo desconhecido e contrato HTTP/autorização.

## Verificação

- `python -m team_amazon.persistence migrate` — aplicado uma vez; segunda execução retornou `versions: []`.
- `python -m compileall -q src/team_amazon tests/test_usage_consumption.py` — passou.
- `git diff --check` — passou (somente avisos de normalização LF/CRLF do Git).
- `python -m pytest -q tests/test_usage_consumption.py -m integration` — **2 passed**.
- `python -m pytest -q tests/test_persistence.py` — **3 passed**.

## Estado da story

`US-19-03` permanece `partial/pending_review`: o consumo contextual e a exposição de versão/escopo de autorização agora são verificáveis, mas o produto ainda precisa conectar snapshots de regras efetivas (teto/validade por agente) e uma fonte de medição real autorizada. Não foram feitas chamadas ou mutações Amazon; o endpoint é apenas registro/consulta interna.

## Pendências e limites seguros

- O endpoint de gravação exige autorização `prepare` (operador/admin); agentes externos não recebem credenciais nem gravam diretamente.
- A tabela aceita somente `cost_domain='ai'`; Ads continua em `budget_envelopes/budget_reservations`.
- Não há tarifação inferida quando a origem não mede custo: o resultado fica `unknown` e bloqueia a indicação de custo disponível.
