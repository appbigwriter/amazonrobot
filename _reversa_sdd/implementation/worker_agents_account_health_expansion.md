# Worker agents — expansão de saúde da conta (SPEC-27)

## Objetivo

Completar a camada local de avaliação de saúde/conformidade sem transformar
ausência de dados em saúde, sem prometer aprovação e sem enviar suporte ou
alterar estado externo.

## Entregas

- `summarize_health(result)` cria uma projeção segura para dashboard: mantém
  `unknown` quando há `waiting_data`, cobertura indisponível ou lacunas;
  contabiliza severidade e ordena achados por `critical`, `high`, `normal`.
  Quando há observações suficientes, a classificação é `at_risk` ou
  `observed`, mas o campo `health_claim` permanece `observed_only`.
- `prepare_correction_plan(findings, case_ref, owner_id, authorized)` gera
  plano local com responsável, documentos, ação e critério verificável. Falta de
  confirmação/ação/critério mantém `waiting_data`; o resultado inclui
  `authorization_required`, `send_status=not_sent` e `external_action=none`.
- Os contratos existentes de avisos, regras, documentos, evidências e
  `verify_resolution` permanecem preservados.

## Stories e evidências

| Story | Evidência local | Status |
|---|---|---|
| US-27-01 Inventariar avisos/cobertura | `assess_account_health` + `summarize_health`; acesso ausente gera `unknown` | implementado para revisão |
| US-27-02 Relacionar regras/documentos | contrato existente mantém `rule_refs`, escopo, documentos e lacunas | implementado para revisão |
| US-27-03 Preparar correção/escalonamento | `prepare_correction_plan` exige responsável/critério e não envia | implementado para revisão |
| US-27-04 Verificar resolução/recorrência | `verify_resolution` exige estado posterior e evidência | implementado para revisão |

## Testes

`tests/test_account_health.py` agora contém 12 cenários, incluindo cobertura
ausente, severidade observada, plano pronto e hipótese pendente.

```text
python -m pytest -q tests/test_account_health.py
12 passed in 0.08s

Regressão combinada dos módulos de agentes/domínios:
195 passed in 0.63s
```

## Revisão de autorização, evidência e idempotência

- Nenhuma função envia mensagem, cria contestação ou altera documento; qualquer
  ação externa permanece autorização explícita e integração do serviço raiz.
- `summarize_health` apenas projeta resultado já observado; não infere ausência
  de avisos nem resultado comercial.
- Planos mantêm lacunas e estado `not_sent`; resolução continua exigindo fonte,
  data e evidência posterior.
- O plano é determinístico para a mesma lista, caso e responsável. Persistência,
  deduplicação de tarefas e correlação/auditoria ficam para o serviço raiz.

## Limitações

Não foram acessados `.env`, Supabase, APIs Amazon ou conectores de suporte.
Regra de negócio/fonte real, verificação de identidade do responsável e
persistência de tarefas precisam ser fornecidas na integração autorizada.
