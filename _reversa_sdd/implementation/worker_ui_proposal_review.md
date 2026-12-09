# Worker UI — revisão factual da proposta

## Escopo

Melhoria do comparador modal de propostas em `/aprovacoes`.

## Implementado

- Comparação antes/depois mantém revisão, status e payload hash visíveis.
- Seção “Base factual da revisão” renderiza evidências vinculadas com acesso disponível, proibido, indisponível ou quarentena.
- Ausência de evidência não é apresentada como confirmação; o comparador mantém decisão sujeita à competência e revalidação server-authoritative.
- Foco, Escape, fechamento e estados de aprovação existentes permanecem preservados.
- Reviewer/admin pode aprovar, rejeitar ou solicitar ajustes em revisão `draft`; rejeição/ajustes exigem motivo mínimo de 10 caracteres.
- Rejeição e ajustes enviam `payload_hash`, `revision_id`, contexto e `idempotency_key` aos endpoints reais `/api/proposals/{id}/reject` e `/api/proposals/{id}/request-changes`; a modal só fecha após confirmação do servidor.
- Falhas retryable permanecem como resultado desconhecido, sem afirmar que a decisão foi registrada; a chave é reutilizada em nova tentativa.
- Aprovação, rejeição e solicitação de ajustes descartam respostas de uma revisão anterior se a revisão do comparador mudar durante a ação.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       34 passed (34)

npm run build
tsc -b && vite build
✓ built
```

## Limites

Smoke browser continua pendente. Publicação externa nunca é acionada pelo comparador; decisões apenas atualizam o estado persistido no serviço.
