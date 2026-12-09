# UI entrega de notificações — prévia segura

## Entrega

- Notificações agora oferecem prévia de entrega por canal para operador/admin usando `POST /api/notifications/{id}/delivery-preview`.
- A UI mostra `pending`, `suppressed`, `expired` e outros estados sem afirmar envio; a ação é explicitamente prévia e não dispara canal externo.
- Motivo server-authoritative de supressão (por exemplo, canal não configurado) é apresentado na própria linha e na mensagem com foco recuperável.
- Contrato cliente normaliza `content`, destinatário, canal e razão sem expor credenciais ou dados de provider.
- Operador/admin pode reconciliar um retorno já observado (`accepted`, `delivered`, `failed`, `suppressed`, `expired` ou timeout desconhecido) com `expected_version`; `unknown` permanece inconclusivo e recomenda reconciliação antes de repetir.
- O histórico usa o `next_cursor` retornado pelo servidor e oferece “Carregar notificações anteriores” sem loop automático ou duplicação local.
- O histórico permite filtrar severidade e tipo de evento no servidor; aplicar filtros reinicia o cursor e não mistura páginas de recortes diferentes.
- Ao aplicar filtros sem resultados, o foco é movido para o estado vazio; a leitura não fica perdida entre o formulário e a lista ausente.
- Preferências de canais e frequência são controladas pelo snapshot server-authoritative; após salvar ou trocar contexto, a UI não mantém valores antigos no formulário.
- Severidade e tipo de evento também são limpos ao trocar o contexto autorizado, evitando recortes silenciosos herdados da conta anterior.
- A primeira consulta após a troca recebe filtros vazios explicitamente; o reset não depende de um render posterior do React.
- Respostas assíncronas antigas são descartadas por contador de requisição e não podem sobrescrever notificações do contexto atual.
- Marcações, prévias, reconciliações e salvamento de preferências também verificam o contador antes de aplicar respostas, evitando mutações visuais fora do contexto.
- O contador é reiniciado pela chave contextual completa antes de cada carga, incluindo troca de conta/marketplace e conexão.

## Evidências

- Teste de API valida contexto, canal e resposta `suppressed` sem envio.
- Teste de API cobre preservação do cursor de paginação.
- Teste de API cobre filtros de severidade e tipo de evento.
- Teste de domínio cobre estados `suppressed` e `expired`/desconhecido.
- `npm test -- --run` e `npm run build` executados após a alteração.

## Limites

- A UI não chama provider nem executa retry automático; reconciliação apenas persiste o retorno informado pelo operador com revalidação no servidor.
