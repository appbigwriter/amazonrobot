# Worker agents — contratos de segurança e observabilidade

## Stories atendidas

- `Redactor.value` saneia strings e estruturas aninhadas em auditoria,
  incluindo chaves de token, segredo, senha, autorização, cookie e access key;
  `AuditLog.record` nunca armazena metadata aberta.
- `UsageEvent` registra tarefa, agente, unidades, moeda, período e custo
  conhecido/estimado/desconhecido sem aceitar NaN, negativo, bool ou custo
  incompatível com o status.
- `UsageLedger` mantém limite próprio de consumo de IA, bloqueia
  `cost_limit_reached`, respeita moedas e recusa total agregado de moedas
  incompatíveis. Não usa orçamento de Ads.
- `HealthStatus` separa aplicação, fila, armazenamento e conectores; ausência
  começa em `unknown`, portanto nunca declara saúde por falta de observação.

## Arquivos e verificação

- `src/team_amazon/security.py`
- `tests/test_security_contracts.py`: redaction recursivo, limites/custos,
  moedas incompatíveis, valores ambíguos e estados de saúde.
- `python -m pytest -q tests/test_security_contracts.py tests/test_platform_runtime.py` —
  **28 passed**.

## Limitações

Os contratos são locais/in-memory e não substituem persistência, telemetria
distribuída, política de retenção ou provedor de segredos. Nenhuma chamada
externa e nenhuma alteração API/UI foram realizadas.
