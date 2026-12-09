# Worker agents — S01 (fundação de runtime)

## Stories e arquivos

- **US-26-01 (fundação executável):** `app/contracts/models.py` define `AgentSpec`, `AgentRun`, `Limits` e contratos serializáveis; `app/agents/runtime.py` registra versões e rejeita esquema de saída ausente.
- **US-26-02 (fundação executável):** `ToolGateway` usa allowlist de ferramentas, escopo de conta/marketplace/produto e auditoria de chamadas negadas.
- **US-26-03/04 (fundação executável):** `SessionExecutor` aplica passos, custo, pausa cooperativa e estados explícitos; resultados inválidos não viram propostas executáveis.

## Evidências

`tests/agents/test_runtime.py` comprova rejeição de contrato incompleto, isolamento entre contas, autorização obrigatória para modo `action`, auditoria de negação e limite de passos. Teste executado: `python -m pytest -q` (16 passed).

## Limitações e revisão

Runtime é local e provider-agnostic. Não há SDK, rede, shell arbitrário ou credenciais. `action` permanece bloqueado sem autorização determinística; integração com SPEC-07/SPEC-08 deve fornecer o executor externo e reconciliação. Custos são informados pelo host e não inventados. Contrato compartilhado escolhido: `app/contracts`; nenhum segundo modelo foi criado.

