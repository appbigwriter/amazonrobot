# Worker UI — navegação acessível

## Escopo

Os links da navegação principal agora expõem `aria-current="page"` somente para a rota ativa. O estado visual existente foi preservado, e rotas inativas não recebem o atributo.

Ao navegar, o foco é movido para o primeiro título `h1` do conteúdo principal, dando contexto imediato a teclado e leitores de tela.

## Evidências

- Helper `routeAriaCurrent` coberto por teste unitário para rota ativa e inativa.
- `npm test -- --run` e `npm run build` executados após a alteração.

## Limites

- A alteração não cria roteamento novo nem altera autorização/contexto.
- Smoke test com leitor de tela permanece pendente neste ambiente.
