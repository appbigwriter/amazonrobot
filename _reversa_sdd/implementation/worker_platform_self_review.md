# Auto-revisão — Plataforma (S00–S04 + componentes 44–48)

## Resultado

O runtime offline cobre as invariantes de segurança e domínio das stories
priorizadas até S04. Componentes 44–48 têm contratos puros e cenários negativos.
O contrato de integração está explícito em `shared_bridge.py`: `app/contracts`
é a fronteira de mensagens para agentes/UI; `src/team_amazon` é o runtime rico.

## Matriz de cenários executáveis

| Área | Cobertura | Teste |
|---|---|---|
| SPEC-01 | sessão, papel, revogação e contexto | `test_session_and_role_boundary`, `test_revocation_blocks_existing_session` |
| SPEC-02 | identidade SKU e conflito otimista | `test_offer_identity_and_optimistic_conflict` |
| SPEC-03 | viabilidade, preview, duplicidade e proveniência | `test_viability_and_assisted_mode`, `test_import_preview_rejects_duplicate_and_preserves_provenance` |
| SPEC-04 | checksum, escopo e contradição | `test_evidence_scope_and_conflict` |
| SPEC-05 | ausência e divisão por zero | `test_metrics_do_not_turn_missing_data_into_zero` |
| SPEC-06 | ciclo, transição e evidência | `test_workflow_rejects_cycle_and_unverified_completion` |
| SPEC-07/08 | orçamento, revisão, idempotência e reconciliação desconhecida | `test_execution_is_assisted_and_idempotent`, `test_pause_is_not_optimistic_and_budget_is_explicit` |
| SPEC-09/39 | contratos de UI e bridge | `test_shared_contract_bridge_is_serializable` |
| SPEC-10 | auditoria, saneamento e limite de loop | `test_security_sanitizes_and_limits` |
| SPEC-44..48 | timeline, pausa, envelope, formulário e quadro | `test_timeline_order_filter_and_pagination`, `test_board_does_not_bypass_blocked_dependency`, `test_pause_is_not_optimistic_and_budget_is_explicit` |

## Comandos e resultado

- `python -m unittest discover -s tests -p 'test_*.py' -v` — **17/17 OK**.
- `python -m pytest -q` — **27/27 OK** no repositório (inclui testes de outros workers).
- `python -m compileall -q src/team_amazon tests` — **OK**.

## Limitações honestas

Persistência, HTTP, UI assistiva completa, secret manager e conectores Amazon
oficiais ainda não estão implementados. Não há capacidade comprovada no
`.env`; ele não foi lido nem seus valores registrados. O `.env` atual foi
declarado de outra aplicação, então qualquer leitura/escrita Supabase fica
suspensa até o schema `custom_amazonrobot` e o novo ambiente serem confirmados.
Qualquer acesso real, escrita externa ou piloto deve permanecer bloqueado até
autorização e evidência.
