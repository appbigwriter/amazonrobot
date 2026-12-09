# Worker UI — avisos operacionais derivados da auditoria

## Escopo

A rota `/notificacoes` agora usa os contratos persistidos `GET /api/notifications`, `POST /api/notifications/{id}/read`, `GET/PUT /api/notifications/preferences` no contexto ativo. Canais externos continuam sem envio real.

## Implementado

- Estado conectado, vazio, loading, erro/retry e atualização manual.
- Filtro de não lidas, paginação contratual e marcação individual com `expected_version`.
- Preferências de canais/frequência com versão; canais externos aparecem como solicitados/pendentes quando não configurados pelo servidor.
- Estados de concorrência/erro permanecem visíveis; sem afirmar envio de e-mail, SMS ou webhook.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       32 passed (32)

npm run build
tsc -b && vite build
✓ built
```

## Limites

US-24 continua parcial: agrupamento avançado, tracking de entrega/acesso e canais externos ainda dependem do servidor/configuração. Sem smoke browser neste ambiente.
