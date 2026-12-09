# UI timeline de auditoria — estados e teclado

## Entrega

- A timeline apresenta resultados `recorded`, `failed`, `partial`, `blocked` e `unknown` com rótulos e classes seguras; estados desconhecidos não são sucesso.
- Erros, stale e forbidden do carregamento ou do detalhe recebem foco para recuperação por teclado; a abertura do detalhe mantém retorno ao botão de origem e Escape.
- A lista é anunciada como região viva, preservando o histórico server-authoritative e o cursor opaco.

## Evidências

- Teste de domínio cobre resultado desconhecido e registrado.
- `npm test -- --run` e `npm run build` executados após a alteração.

## Limites

- Smoke test de navegador permanece pendente neste ambiente.
