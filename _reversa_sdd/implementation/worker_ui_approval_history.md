# Worker UI — histórico e revogação de decisões

## Escopo

Incremento SPEC-20 usando `GET /api/proposals/{proposal_id}/approvals` e `POST /api/proposals/{proposal_id}/revoke`. A decisão permanece server-authoritative e não publica nada na Amazon.

## Implementado

- Cliente normaliza decisão, revisão, hash, ator, motivo e timestamp.
- Página de aprovações mantém a proposta selecionada após fechar o comparador e exibe histórico persistido.
- Revogação só aparece para reviewer/admin quando a última decisão é aprovação da revisão atual.
- Motivo mínimo de 10 caracteres e UUID idempotente estável durante retry.
- Estados loading/empty/error/retry/saving e resposta de revogação explícita.
- Revisão aprovada pode ser revalidada pelo endpoint de despacho; a UI informa
  autorização atual e explicita que `external_execution=false`.
- Revogação e revalidação descartam respostas antigas após troca de proposta/contexto ou início de outra ação.
- Retry do histórico usa o mesmo guarda de escopo, evitando que uma leitura anterior ou uma tentativa manual sobrescreva a proposta atual.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       25 passed (25)

npm run build
tsc -b && vite build
✓ built
```

## Limites

Rejeição/solicitação de ajustes e smoke browser permanecem pendentes; revogação é limitada ao endpoint existente e o servidor revalida papel, revisão e estado.
