# Worker UI — resiliência do dashboard

## Escopo

Melhoria de leitura parcial para SPEC-12: dashboard e status de integrações são consultas independentes e não devem apagar dados já exibidos quando uma delas falha.

## Implementado

- `loadData` usa `Promise.allSettled` para separar falha do dashboard de falha de integrações.
- Dashboard bem-sucedido com status de conexão indisponível fica `partial`, preservando cartões/filas.
- Falha do dashboard com dados anteriores fica `stale`; sem dados anteriores permanece `error`/`forbidden` conforme resposta.
- Erro de integrações informa que dados principais foram consultados, sem sinalizar saúde falsa.
- Painel exibe `partial`, `stale` e `forbidden` mesmo quando há cartões anteriores, incluindo o timestamp do snapshot retornado pelo servidor.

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

O smoke browser e teste contra API live permanecem pendentes; o comportamento é implementado no compositor de estado do frontend e as autoridades continuam no servidor.
