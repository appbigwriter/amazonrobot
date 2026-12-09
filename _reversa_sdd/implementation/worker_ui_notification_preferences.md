# Worker UI — preferências e canais

## Escopo

US-24-03 / S22: preferências de avisos e canais com autoridade do servidor.

## Implementado

- Preferências são carregadas e salvas apenas pelo contrato contextual autorizado, incluindo `expected_version`.
- O formulário remonta após uma resposta persistida para refletir os canais solicitados pelo servidor, sem manter valores locais obsoletos.
- `pending_reasons` retornados pelo servidor aparecem como pendências explícitas; canais externos não são apresentados como entregues.
- Papéis sem `operate/admin` têm formulário somente leitura; erro, loading, retry e conflito permanecem visíveis.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       38 passed (38)

npm run build
tsc -b && vite build
✓ built
```

## Limites

Nenhum canal externo é acionado pela UI. Smoke browser e verificação de entrega permanecem pendentes.
