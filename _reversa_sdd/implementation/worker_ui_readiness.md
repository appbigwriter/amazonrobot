# Worker UI — readiness Ads/Personalização

## Escopo

Conectado às rotas `/crescimento` e `/personalizacao` usando `GET /api/products/{id}/recommendations` com contexto ativo. O painel é somente leitura: não cria campanhas, programas ou efeitos externos.

## Implementado

- Seletor de produto por contexto, com limpeza ao trocar contexto, área ou produto.
- Estados de acesso vazio, carregando, erro com retry e resultado vazio.
- Status editoriais `pending`, `not_recommended` e `eligible_for_review` com rótulos compreensíveis; estados desconhecidos permanecem visíveis sem inferir elegibilidade.
- Exibe fundamentos, bloqueios, evidências requeridas/referenciadas, próximo passo e efeitos declarados pelo servidor.
- Mensagem explícita de que a leitura foi calculada a partir das evidências retornadas e não alterou nenhuma campanha/programa.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       27 passed (27)

npm run build
tsc -b && vite build
✓ built
```

## Limites

Não há smoke browser nem endpoint de mutação de Ads/Personalização neste incremento. A prontidão continua parcial até o servidor fornecer evidências e permissões reais para a decisão correspondente.
