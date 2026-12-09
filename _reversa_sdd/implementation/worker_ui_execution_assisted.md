# Worker UI — execução assistida e reconciliação

## Escopo

Incremento conectado aos contratos `POST /api/executions/prepare`, `GET /api/executions`, `POST /api/executions/{id}/send` e `POST /api/executions/{id}/reconcile`. Não há publicação automática Amazon.

## Implementado

- `ApiClient` normaliza execução, payload/hash, status, modo, versão, referências e verificação.
- `/aprovacoes` exibe execução da proposta selecionada.
- Preparação exige proposta aprovada e usa UUID idempotente estável.
- Envio usa `expected_version` e chave idempotente; texto informa que é modo assistido.
- Reconciliação aceita `confirmed`, `partial`, `unknown` e `failed`, preservando estado desconhecido sem sucesso fictício.
- Estados loading/empty/error/retry/saving e permissões operador/admin.
- Consultas e mutações descartam respostas antigas após trocar proposta/contexto, mantendo o histórico server-authoritative atual.
- O histórico, readback e exportação reiniciam pelo escopo contextual completo, evitando reutilizar execução de outra conta ou marketplace.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       69 passed (69)

npm run build
tsc -b && vite build
✓ built
```

## Limites

Execução real externa permanece fora do escopo; a tela só chama o fluxo assistido autorizado e aguarda reconciliação. Smoke browser permanece pendente.
