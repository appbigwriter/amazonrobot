# Worker agents — fontes e resolução da entrevista (SPEC-11)

## Objetivo

Completar o contrato local de onboarding sem exigir mutação direta do objeto:
fontes são adicionadas com revisão/idempotência e contradições só desaparecem
após escolher explicitamente uma fonte participante.

## Entregas

- `src/team_amazon/onboarding_flow.py`
  - `add_onboarding_source`: valida modo/ref, preserva label/escopo/status,
    rejeita conflito de mesmo ref e repetições são idempotentes;
  - `resolve_onboarding_contradiction`: exige revisão, fonte presente no
    conflito, mantém valor/proveniência escolhidos e registra histórico;
  - exportação dos novos contratos sem executar diagnóstico ou ação externa.
- `tests/test_onboarding_flow.py`: onze cenários de fonte versionada,
  idempotência, conflito, resolução citada e revisão obsoleta.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-11-01 Salvar operação/progresso | reforçado | fonte tem revisão otimista e deduplicação estável. |
| US-11-02 Mapear fontes/produtos | implementado para revisão | mapeamento tipado preserva origem e escopo sem mutação direta. |
| US-11-03 Entrevista adaptativa | reforçado | contradição exige seleção de fonte e registra resolução. |
| US-11-04 Revisar/iniciar diagnóstico | preserva gate | resolução não inicia tasks nem acesso externo; `prepare_diagnostic` continua aguardando lacunas. |

## Verificação

```text
python -m pytest -q tests/test_onboarding_flow.py
11 passed in 0.05s
```

## Limites e autorização

- Nenhuma Amazon, Supabase, credencial, LLM ou fonte externa foi acessada.
- O módulo mantém fontes fornecidas; autoridade, persistência, retenção e
  autorização real continuam no serviço raiz.
- Resolver uma contradição não confirma o fato externamente nem cria tarefas;
  apenas torna a resposta escolhida explícita para a próxima revisão.
