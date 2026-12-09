# Worker UI — avisos operacionais derivados da auditoria

## Escopo

A rota `/notificacoes` agora consulta `GET /api/audit` no contexto ativo e destaca eventos com resultado `failed`, `unknown`, `partial`, `blocked` ou `error`. Não foi inventado um endpoint de notificações.

## Implementado

- Estado conectado, vazio, loading, erro/retry e atualização manual.
- Agrupamento inicial por resultado de atenção, preservando ação, objeto, data, ator e referências autorizadas.
- Aviso explícito de que os itens são uma leitura transitória da auditoria: não há marcação de lido, preferências ou canal persistido.
- Helper `attentionEvents` testado isoladamente.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       31 passed (31)

npm run build
tsc -b && vite build
✓ built
```

## Limites

US-24 continua parcial: backend ainda não fornece entidade/canal de notificações, agrupamento persistente, preferências ou tracking de entrega/acesso. Sem smoke browser neste ambiente.
