# UI notificações — recuperação de foco e severidade

## Entrega

- O painel usa foco recuperável para erro/empty, refresh manual e confirmação de marcar como lida ou salvar preferências; o carregamento automático inicial não rouba foco.
- A lista de notificações é uma região viva e focável, permitindo que leitores de tela anunciem o resultado de uma atualização.
- Severidades e estados de entrega usam rótulos/classes factuais; valores desconhecidos não são exibidos crus nem tratados como sucesso.
- O fluxo de preferências continua server-authoritative e não envia canais externos.
- Ao perder conexão, lista/preferências e prévias deixam de ser exibidas como atuais; o estado offline recebe foco.
- Falhas de prévia/reconciliação usam `role="alert"`/`aria-live="assertive"`; estados pendentes ou desconhecidos permanecem anúncios polidos.
- Falhas de cada item (`failed`, `blocked`, `expired` ou `error`) recebem foco no feedback correspondente; estados informativos não roubam foco.
- Chaves de grupo/item incluem o contexto ativo, evitando que prévias ou reconciliações locais sejam reaproveitadas quando escopos distintos compartilham o mesmo identificador.

## Evidências

- Teste de domínio cobre severidade desconhecida, crítica e estado não lido.
- `npm test -- --run`: 69 testes aprovados em 2 arquivos.
- `npm run build`: executado após a alteração.

## Limites

- Smoke test de navegador permanece pendente neste ambiente.
