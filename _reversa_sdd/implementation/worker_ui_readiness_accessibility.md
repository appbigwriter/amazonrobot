# UI Ads/Custom readiness — acessibilidade e estados

## Entrega

- O painel de prontidão Ads e Custom normaliza estados `pending`, `blocked`, `not_recommended` e `eligible_for_review`; estados não reconhecidos são exibidos como “Estado desconhecido”, sem inferir elegibilidade.
- Cada nova consulta limpa o resultado anterior para não manter recomendação de outro recorte enquanto a resposta está pendente.
- O resultado recebe foco após resposta e o container de erro ou empty recebe foco para navegação por teclado/leitor de tela; o resultado é anunciado com `aria-live`.
- Nenhuma ação externa foi adicionada: readiness continua somente leitura e depende das evidências retornadas pelo servidor.
- Recomendações antigas são descartadas após troca de produto/contexto; estados e mensagens não são renderizados offline e o aviso recebe foco.
- A troca de conta ou marketplace usa o escopo contextual completo antes de limpar e aceitar novas recomendações, evitando misturar readiness entre contextos autorizados.

## Evidências

- Teste de domínio cobre estados bloqueado e desconhecido.
- `npm test -- --run` e `npm run build` executados após a alteração.

## Limites

- Smoke test de navegador permanece pendente neste ambiente.
