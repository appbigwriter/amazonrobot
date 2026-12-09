# Worker UI — confirmação de contexto ativo

## Escopo

Endurecimento do seletor contextual para US-22-04/US-39-01.

## Implementado

- Opções retornadas pela sessão não são tratadas como contexto ativo antes de confirmação assíncrona.
- Estado inicial e encerramento de sessão exibem “Sem contexto ativo”, mesmo quando existem opções disponíveis.
- Troca recusada mantém o contexto anterior; troca confirmada atualiza o contexto e filtros dependentes.
- Teste unitário cobre ausência de confirmação e resposta nula.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       39 passed (39)

npm run build
tsc -b && vite build
✓ built
```

## Limites

Expansão administrativa de escopos continua dependente de endpoint de usuários; smoke browser permanece pendente.
