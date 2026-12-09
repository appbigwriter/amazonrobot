# Worker agents — notificações e regras (SPEC-24 / SPEC-37)

## Escopo

Slice autônomo dos contratos de domínio para a central interna de atenção e
conhecimento contextualizado. A implementação é local e determinística; não
chama Amazon, Supabase, provedores de mensagens ou ferramentas externas.

## Stories cobertas

| Story | Status local | Evidência |
|---|---|---|
| US-24-01 Receber avisos internos relevantes | implementado para revisão | `create_notification` rejeita contexto/objeto não autorizado sem revelar conteúdo; requer destinatário e origem. |
| US-24-02 Agrupar e reconhecer notificações | implementado para revisão | `group_notifications` preserva `event_ids`, histórico e maior severidade; `mark_read` é idempotente e reaplica destinatário/escopo. |
| US-24-03 Preferências e canais | implementado para revisão | `save_preference` deixa canal externo `pending` até configuração e autorização explícitas; não realiza envio de teste. |
| US-24-04 Acompanhar entrega e acesso | implementado para revisão | `prepare_delivery` revalida acesso e suprime conteúdo protegido; `reconcile_delivery` mantém timeout como `unknown` e não repete cegamente. |
| US-37-01 Registrar fontes e contexto | implementado para revisão | `register_rule` exige identificador, versão, data, escopo e resumo; fonte/suporte ausentes impedem promoção a `reviewed`. |
| US-37-02 Validar aplicabilidade e contradições | implementado para revisão | `validate_applicability` separa aplicável, condicionado, inconclusivo e conflito; marketplace/categoria divergentes não são reaproveitados. |
| US-37-03 Recuperar conhecimento com evidência | implementado para revisão | `retrieve_rules` retorna somente regra revisada com fonte/suporte no contexto e sempre expõe referências; `execution_effect=False`. |
| US-37-04 Atualizar e reavaliar dependências | implementado para revisão | `update_rule` preserva versão histórica, `supersedes` e decisões afetadas/reavaliação. |

## Arquivos

- `src/team_amazon/notifications.py` — normalização, listagem paginada,
  agrupamento, leitura, preferências, preparação e reconciliação sem despacho.
- `src/team_amazon/rules.py` — registro, aplicabilidade, recuperação e
  versionamento de conhecimento sem efeito sobre autorização/execução.
- `tests/test_notifications.py` — oito cenários de escopo, acesso,
  agrupamento, preferências e entrega.
- `tests/test_rules_contract.py` — oito cenários de fonte, escopo, conflito,
  recuperação e atualização.

## Verificação

```text
python -m pytest -q tests/test_notifications.py tests/test_rules_contract.py
16 passed in 0.10s

python -m pytest -q \
  tests/test_notifications.py tests/test_rules_contract.py \
  tests/test_analysis_quality.py tests/test_programs_support.py \
  tests/test_experiments.py tests/test_custom_readiness.py \
  tests/test_ads_readiness.py tests/test_account_health.py \
  tests/test_listing_quality.py tests/test_catalog_quality.py \
  tests/test_evidence_contracts.py tests/test_metric_quality.py \
  tests/test_security_contracts.py tests/test_platform_runtime.py \
  tests/test_amazon_read.py tests/test_economics.py tests/test_amazon_schema.py \
  tests/test_interview_ai.py tests/test_marketplace.py tests/test_recommendations.py \
  tests/agents tests/test_orchestrator.py
191 passed in 0.61s
```

## Revisão de segurança e limites

- Autorização e isolamento são reaplicados no read/command local; ausência ou
  revogação retorna `None`/`suppressed` sem refletir título ou objeto.
- Evidência, fonte, data e escopo são campos explícitos; conflito e resultado
  desconhecido não viram sucesso.
- Conteúdo de regra é dado não confiável: nenhum resumo pode alterar regras de
  autorização, ferramentas ou execução (`execution_effect=False`).
- Idempotência foi aplicada à leitura; tentativas externas ainda exigem
  integração com executor/reconciliação, idempotência do provedor e persistência
  no serviço de raiz.
- Paginação, preferências e versionamento são contratos locais; não substituem
  revalidação no servidor/API nem política de retenção/horários da interface.
- Não houve leitura do `.env`, chamadas Supabase, Amazon ou envio de mensagens.

## Pendências de integração

O root deve conectar estes contratos ao serviço persistente/API, registrar
auditoria/correlação e fornecer uma verificação de acesso real por objeto. Canais
externos, entrega, consulta de status pós-timeout e criação de tarefas de
reavaliação continuam deliberadamente sem mutação externa neste slice.
