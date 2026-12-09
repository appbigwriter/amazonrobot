# Worker Platform — S19 Custom activation guard

## Entrega

Endureci o handoff de ativação Custom sem executar qualquer operação externa:

- O service confirma que o produto da proposta ainda pertence ao contexto antes de preparar o handoff.
- `correlation_id` agora funciona como chave de replay: a mesma solicitação retorna a evidência já registrada; uma correlação reutilizada com revisão/modelo/regra diferentes falha com `custom_activation_correlation_conflict` (HTTP 409).
- O resultado persistido inclui correlação, revisão e versões atuais do modelo/regra para auditoria e reconciliação posterior.
- A resposta continua `activation_status=not_started`, `activation_requested=false`, `verify_after=true` e `external_mutation=not_executed`.

## Arquivos

- `src/team_amazon/api_service.py`
- `src/team_amazon/api.py`
- `tests/test_custom_api.py`

## Verificação

```text
python -m pytest -q tests/test_custom_api.py tests/test_custom_proposals.py
12 passed, 188 warnings in 1.12s
python -m compileall -q src/team_amazon tests
git diff --check
```

Os avisos são depreciações do FastAPI/Python no ambiente. Nenhuma chamada Amazon, gravação Supabase ou migração foi executada.

## Pendência

A reconciliação física pós-ativação permanece responsabilidade de um executor externo autorizado; este endpoint apenas registra handoff verificável.
