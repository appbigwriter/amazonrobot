# Worker UI — publicação assistida e readback

## Escopo

Endurecimento do painel de execução assistida em `/aprovacoes`, sem publicação automática na Amazon.

## Implementado

- O painel mantém o histórico local visível quando o readback `GET /api/executions` falha; marca a leitura como stale e oferece atualização explícita.
- Envio assistido mantém a chave idempotente durante falha retryable. A UI informa que o resultado é desconhecido e orienta atualizar o status antes de decidir.
- Falha retryable durante reconciliação bloqueia nova reconciliação até readback confirmado, evitando duplicação ou falsa conclusão.
- Estados `unknown` e `partial` são apresentados como inconclusivos/stale; `failed` como falha; `confirmed` como confirmação persistida, sem extrapolar para sucesso externo.
- Botão de readback está disponível para operador/admin e o servidor continua revalidando permissão, versão e contexto.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       35 passed (35)

npm run build
tsc -b && vite build
✓ built
```

## Limites

Não foi executado smoke browser. A reconciliação continua dependente de evidência/retorno do serviço; nenhuma confirmação é inventada pela UI.
