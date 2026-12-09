# UI notificações — recuperação de foco e severidade

## Entrega

- O painel usa foco recuperável para erro/empty, refresh manual e confirmação de marcar como lida ou salvar preferências; o carregamento automático inicial não rouba foco.
- A lista de notificações é uma região viva e focável, permitindo que leitores de tela anunciem o resultado de uma atualização.
- Severidades e estados de entrega usam rótulos/classes factuais; valores desconhecidos não são exibidos crus nem tratados como sucesso.
- O fluxo de preferências continua server-authoritative e não envia canais externos.

## Evidências

- Teste de domínio cobre severidade desconhecida, crítica e estado não lido.
- `npm test -- --run`: executado após a alteração.
- `npm run build`: executado após a alteração.

## Limites

- Smoke test de navegador permanece pendente neste ambiente.
