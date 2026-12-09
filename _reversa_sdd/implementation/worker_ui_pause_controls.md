# Worker UI — barreira de pausa contextual

## Escopo

Conectado aos contratos `GET /api/pause`, `POST /api/pause/request`, `POST /api/pause/confirm` e `POST /api/pause/resume`. A UI não executa ações externas; exibe a barreira persistida e deixa o servidor validar papel e versão.

## Implementado

- Configurações mostra estado `running`, `requested` ou `paused`, geração, versão, ator e motivo.
- Reviewer/admin pode solicitar pausa com motivo, confirmar uma solicitação e retomar uma pausa.
- Papéis de leitura/operação veem o estado, mas não recebem controles de mutação.
- Toda mutação envia `expected_version`; conflito permanece erro server-authoritative com retry de leitura.
- Troca de contexto limpa estado e carrega a barreira do novo contexto.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       28 passed (28)

npm run build
tsc -b && vite build
✓ built
```

## Limites

Não há smoke browser/leitor de tela neste ambiente. A UI não expõe geração/cursor como ação do operador e não assume que solicitar pausa equivale a pausa confirmada.
