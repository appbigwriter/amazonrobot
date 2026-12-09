# Worker Platform — S21 — contrato da matriz de capacidade Amazon

## Slice

- Story relacionada: `US-03-02` — Conectar fonte e registrar cobertura.
- Escopo efetivamente entregue: completar o contrato local de `/api/integrations/capabilities` com fonte, requisitos, limites de validação e lacunas explícitas.
- Limite: nenhuma chamada à Amazon foi executada e nenhum modo de escrita foi habilitado.

## Alterações

- `src/team_amazon/api.py`
  - A capacidade `amazon:listings-read` agora informa `source`, `requirements`, `validated_at`, `evidence_id` e `limitations`.
  - `verification_mode=configuration_only` permanece explícito; `validated_at` e `evidence_id` ficam nulos até haver teste externo/evidência autorizada.
  - A auditoria registra fonte e limitações sem registrar credenciais ou tokens.
- `tests/test_integration_capabilities_api.py`
  - Contrato mockado verifica requisitos, ausência de falsa validação e bloqueio de escrita.

## Verificação

Comandos executados:

```text
python -m pytest -q tests/test_integration_capabilities_api.py
python -m pytest -q tests/test_integration_capabilities_api.py tests/test_integration_status_api.py tests/test_amazon_import_api.py
git diff --check
```

Resultados:

- `4 passed` no foco de capabilities.
- `17 passed` no foco combinado de capabilities/status/importação.
- `git diff --check` sem erros.

## Pendências

- Validação de conexão Amazon real, evidência oficial e cobertura externa continuam pendentes por decisão de segurança/autoridade.
- O arquivo de auditoria de stories permanece `partial`; este slice não transforma `US-03-02` em aceite integral.
