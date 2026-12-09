# Worker UI — confirmação de contexto ativo

## Escopo

Endurecimento do seletor contextual para US-22-04/US-39-01.

## Implementado

- Opções retornadas pela sessão não são tratadas como contexto ativo antes de confirmação assíncrona.
- Estado inicial e encerramento de sessão exibem “Sem contexto ativo”, mesmo quando existem opções disponíveis.
- Troca recusada mantém o contexto anterior; troca confirmada atualiza o contexto e filtros dependentes.
- Respostas tardias de uma troca pendente são ignoradas quando o contexto ativo muda antes da confirmação.
- A recusa server-authoritative recebe foco programático para que teclado e tecnologia assistiva percebam a falha sem perder o contexto anterior.
- A recusa usa `role="alert"`/`aria-live="assertive"`; validação e confirmação continuam anúncios polidos para não interromper a navegação.
- Teste unitário cobre ausência de confirmação e resposta nula.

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

Expansão administrativa de escopos continua dependente de endpoint de usuários; smoke browser permanece pendente.
