# Worker UI — histórico de execução assistida

## Escopo

Extensão da execução assistida em `/aprovacoes` usando `GET /api/executions` já conectado. Não há publicação automática Amazon; cada mutação continua protegida por papel, versão e idempotência.

## Implementado

- Histórico selecionável de todas as execuções persistidas da proposta.
- Filtro por status, incluindo `unknown`/`partial` sem tratar resultado inconclusivo como sucesso.
- Detalhes de versão, modo, hash, horários, referência externa e verificação retornada.
- Seleção preservada após preparar, enviar ou reconciliar.
- Mensagens de reconciliação e limites externos continuam explícitas.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       30 passed (30)

npm run build
tsc -b && vite build
✓ built
```

## Limites

Smoke browser e confirmação de execução externa permanecem pendentes; a UI só registra o estado retornado pelo servidor.
