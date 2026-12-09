# Worker UI — exportação autorizada de execuções

## Escopo

Integração aos contratos `POST /api/exports/executions` e `GET /api/exports/{export_id}`. O usuário solicita explicitamente um snapshot das execuções da proposta; o servidor gera checksum, aplica escopo/contexto, redige o payload e informa expiração.

## Implementado

- Botão `Exportar execuções` no histórico de execução assistida.
- Chave idempotente estável durante retry da mesma ação.
- Criação server-authoritative e download JSON somente após recuperar o snapshot pelo ID retornado.
- Mensagem com ID e expiração; erro de API ou indisponibilidade de download permanece visível.
- Ação disponível para sessão conectada com permissão de leitura; não exige publicação Amazon.
- Exportação invalida respostas antigas ao trocar proposta/contexto e renova a chave idempotente por escopo.
- Preparar, enviar, reconciliar ou atualizar o histórico também invalida a chave anterior, exigindo novo snapshot para os itens atuais.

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

Sem smoke browser para validar o diálogo nativo de download. O snapshot continua limitado ao payload redigido pelo servidor e expira conforme contrato.
