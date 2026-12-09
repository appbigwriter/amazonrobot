# Worker UI — diagnóstico conectado e rastreável

## Escopo

Melhoria do fluxo `/diagnosticos` usando `POST /api/diagnostics/run` com command id idempotente e resposta server-authoritative.

## Implementado

- Resultado `waiting_data` aparece como “Aguardando dados”, não como sucesso genérico.
- Erro aparece como erro recuperável, mantendo mensagem útil.
- Caso persistido, evidências persistidas, fatos, hipóteses, pendências, tarefas e propostas são exibidos quando retornados.
- Retry da mesma intenção mantém a chave estável até sucesso; mudar produto/objetivo cria nova intenção.
- Nenhuma alteração externa é afirmada; o servidor persiste caso/tarefas/evidências conforme contrato.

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

Timeline completa do caso, smoke browser e aceitação por leitor de tela permanecem pendentes.
