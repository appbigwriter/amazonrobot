# Worker UI — agrupamento de notificações

## Escopo

US-24-02: agrupar e reconhecer notificações internas persistidas.

## Implementado

- Notificações com o mesmo `group_key` são exibidas em grupo, mantendo cada item e sua ação individual de reconhecimento.
- Avisos sem `group_key` permanecem como avisos individuais, sem agrupamento inventado.
- Contagem de grupos e não lidas permanece explícita; filtros, leitura versionada e preferências server-authoritative continuam funcionando.
- Estados offline, loading, vazio, erro/retry e autorização permanecem preservados.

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

Entrega por canais externos continua pendente de configuração/autorização do servidor; smoke browser não executado.
