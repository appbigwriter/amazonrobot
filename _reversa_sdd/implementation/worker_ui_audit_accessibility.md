# UI timeline de auditoria — estados e teclado

## Entrega

- A timeline apresenta resultados `recorded`, `failed`, `partial`, `blocked` e `unknown` com rótulos e classes seguras; estados desconhecidos não são sucesso.
- Erros, stale e forbidden do carregamento ou do detalhe recebem foco para recuperação por teclado; a abertura do detalhe mantém retorno ao botão de origem e Escape.
- A lista é anunciada como região viva, preservando o histórico server-authoritative e o cursor opaco.
- O filtro de correlação usa `correlation_id` server-side e reinicia o cursor, permitindo rastrear uma requisição sem misturar eventos de outros fluxos.
- Carregamentos e detalhes usam contadores de requisição; respostas antigas após troca de contexto ou seleção rápida são descartadas.
- Resultado, tipo de objeto e correlação são limpos ao trocar contexto, e a primeira leitura usa filtros vazios explicitamente.

## Evidências

- Teste de domínio cobre resultado desconhecido e registrado.
- Teste de API cobre o filtro de correlação.
- `npm test -- --run` e `npm run build` executados após a alteração.

## Limites

- Smoke test de navegador permanece pendente neste ambiente.
