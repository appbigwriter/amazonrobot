# UI requisitos de categoria — estados e teclado

## Entrega

- O painel de requisitos exibe status server-authoritative com rótulos distintos para disponível, forbidden, desconhecido e indisponível; nenhum campo é inventado.
- Nova consulta e retry usam o mesmo fluxo de carregamento, limpam resultado anterior e retornam foco ao erro ou ao resultado.
- Resultado é anunciado como região viva e informa explicitamente que cobre apenas campos obrigatórios de nível superior, não validação completa nem publicação.
- Consulta e retry descartam respostas antigas após trocar produto ou contexto autorizado.
- Perda de conexão também limpa o resultado anterior, evitando misturar estado offline com requisitos persistidos.
- Estados de loading/erro/resultado são condicionados à conexão, sem janela visual de dados antigos durante a desconexão.
- Ao perder uma conexão existente, o estado vazio recebe foco para recuperação imediata por teclado.
- A seleção é reiniciada pelo escopo contextual completo, evitando que a mesma identificação de produto carregue requisitos de outra conta ou marketplace.

## Evidências

- Teste de domínio cobre status desconhecido e forbidden.
- `npm test -- --run` e `npm run build` executados após a alteração.

## Limites

- Smoke test de navegador permanece pendente neste ambiente.
