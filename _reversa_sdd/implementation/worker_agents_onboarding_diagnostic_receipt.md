# Worker agents — receipt idempotente de diagnóstico (SPEC-11)

## Objetivo

Registrar a preparação do diagnóstico na sessão de onboarding para que a mesma
chave de comando seja reproduzida sem abrir tarefas ou alterar estado externo.

## Entregas

- `src/team_amazon/onboarding_flow.py`
  - `record_diagnostic_preparation`: grava receipt com revisão otimista,
    contexto/produtos e estado `waiting_data`/`ready_to_start`;
  - `prepare_diagnostic`: reproduz receipt existente como `deduplicated=True`,
    preservando a decisão original mesmo se o acesso atual mudar;
  - contexto estrangeiro, status inválido e comandos malformados falham fechado.
- `tests/test_onboarding_flow.py`: treze cenários, incluindo replay idempotente,
  ausência de tasks, conflito de revisão e contexto estrangeiro.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-11-04 Revisar e iniciar diagnóstico | reforçado | preparação registrada/reproduzida por `command_id`; tasks continuam não criadas. |
| US-11-01 Salvar operação/progresso | reforçado | receipt usa revisão otimista e não duplica comando. |

## Verificação

```text
python -m pytest -q tests/test_onboarding_flow.py
13 passed in 0.07s
```

## Limites e autorização

- Nenhuma Amazon, Supabase, credencial, LLM ou especialista foi acessado.
- O receipt é preparação local: não inicia diagnóstico, não cria tarefas e não
  autoriza ação externa. Persistência raiz deve gravar a transação/auditoria e
  aplicar escopo do servidor.
