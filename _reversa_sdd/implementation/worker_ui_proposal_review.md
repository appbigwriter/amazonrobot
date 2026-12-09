# Worker UI — revisão factual da proposta

## Escopo

Melhoria do comparador modal de propostas em `/aprovacoes`.

## Implementado

- Comparação antes/depois mantém revisão, status e payload hash visíveis.
- Seção “Base factual da revisão” renderiza evidências vinculadas com acesso disponível, proibido, indisponível ou quarentena.
- Ausência de evidência não é apresentada como confirmação; o comparador mantém decisão sujeita à competência e revalidação server-authoritative.
- Foco, Escape, fechamento e estados de aprovação existentes permanecem preservados.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       33 passed (33)

npm run build
tsc -b && vite build
✓ built
```

## Limites

Rejeição/solicitação de ajustes e smoke browser continuam pendentes; publicação externa nunca é acionada pelo comparador.
