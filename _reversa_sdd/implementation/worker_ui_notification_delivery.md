# Worker UI — entrega e acesso de notificações

## Escopo

US-24-04 / S22: tornar entrega, tentativas e acesso das notificações legíveis sem presumir envio externo.

## Implementado

- `delivery_status` é traduzido para estados explícitos: interna, pendente, entregue, falhou, bloqueada ou desconhecida.
- Estados de entrega recebem semântica visual distinta; tentativas e referências de evidência permanecem visíveis.
- Falhas e pendências não são apresentadas como entrega concluída; canais externos continuam declarados como não enviados pela aplicação.
- Estados de loading, erro/retry, vazio, offline e reconhecimento versionado permanecem preservados.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       40 passed (40)

npm run build
tsc -b && vite build
✓ built
```

## Limites

Entrega real por canal externo e smoke browser continuam dependentes do servidor/configuração autorizada.
