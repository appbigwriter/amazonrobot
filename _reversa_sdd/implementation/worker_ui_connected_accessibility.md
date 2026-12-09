# Worker UI — anúncios de erro nos fluxos conectados

## Implementado

- Falhas de cadastro de produto usam `role="alert"`/`aria-live="assertive"` e recebem foco; sucesso e progresso permanecem `status`/`polite`.
- Erros da conversa contextual deixam de parecer estado pendente: são exibidos como estado de erro e recebem foco, sem alterar o contrato ou repetir envio.
- A limpeza por contexto continua removendo mensagens e resultados do escopo anterior.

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

Não há smoke browser/leitor de tela neste ambiente; as regiões live e foco foram verificadas por inspeção estática e build/testes unitários.
