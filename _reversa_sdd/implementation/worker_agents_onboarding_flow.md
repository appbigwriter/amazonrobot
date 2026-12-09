# Worker agents — onboarding e entrevista adaptativa (SPEC-11 S04/S08/S09)

## Objetivo

Fechar o contrato local de progresso de onboarding sem pedir novamente dados
conhecidos, sem tratar “ainda não sei” como zero e sem iniciar diagnóstico sem
escopo/evidência suficientes.

## Entrega

`src/team_amazon/onboarding_flow.py` expõe:

- `create_onboarding_session`: rascunho versionado por operação/conta;
- `save_onboarding_answer`: resposta com origem/data lógica, revisão otimista e
  marcador explícito de desconhecido;
- `add_onboarding_product`: identidade produto/ASIN/SKU vinculada à conta e
  fonte, sem união global por SKU;
- `next_onboarding_questions`: omite campos conhecidos e pergunta resolução
  quando há contradição;
- `prepare_diagnostic`: retorna `waiting_data`/`ready_to_start`, comando e
  alternativa `assisted_import` quando acesso essencial falta, sem criar tasks.

## Stories cobertas

| Story | Status local | Evidência |
|---|---|---|
| US-11-01 Salvar operação/progresso | implementado para revisão | sessão/respostas versionadas e conflito explícito. |
| US-11-02 Mapear fontes/produtos | implementado para revisão | produtos preservam ASIN/SKU/fonte e escopo. |
| US-11-03 Entrevista adaptativa | implementado para revisão | perguntas omitidas para conhecido e resolução de contradições. |
| US-11-04 Revisar/iniciar diagnóstico | implementado para revisão | gate de dados/acesso, comando e alternativa assistida sem execução. |

## Verificação

```text
python -m pytest -q tests/test_onboarding_flow.py
8 passed in 0.07s

Regressão de agentes/domínios/orquestrador:
358 passed in 1.00s
```

## Limitações

O módulo é contrato puro; não persiste no banco, não consulta fontes, não pede
credenciais e não executa diagnóstico. Root deve conectar persistence/API,
auditoria/idempotência e autorização real, mantendo isolamento por contexto.
