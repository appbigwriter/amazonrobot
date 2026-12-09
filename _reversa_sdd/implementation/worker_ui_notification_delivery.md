# UI entrega de notificações — prévia segura

## Entrega

- Notificações agora oferecem prévia de entrega por canal para operador/admin usando `POST /api/notifications/{id}/delivery-preview`.
- A UI mostra `pending`, `suppressed`, `expired` e outros estados sem afirmar envio; a ação é explicitamente prévia e não dispara canal externo.
- Motivo server-authoritative de supressão (por exemplo, canal não configurado) é apresentado na própria linha e na mensagem com foco recuperável.
- Contrato cliente normaliza `content`, destinatário, canal e razão sem expor credenciais ou dados de provider.

## Evidências

- Teste de API valida contexto, canal e resposta `suppressed` sem envio.
- Teste de domínio cobre estados `suppressed` e `expired`/desconhecido.
- `npm test -- --run` e `npm run build` executados após a alteração.

## Limites

- Reconciliação de provider permanece deliberadamente fora do cliente até haver fluxo de autorização/retorno operacional definido; não há dispatch externo.
