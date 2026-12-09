# Worker UI · S02

**Status:** concluído para US-09-01 e US-39-01/02 em modo de demonstração local.

## Stories cobertas

- **US-09-01:** rotas principais preservam shell, cabeçalho e contexto; links
  desconhecidos retornam a `/visao-geral`.
- **US-39-01:** `ContextSelector` lista apenas contextos autorizados pelo fixture,
  exibe conta/marketplace/moeda/fuso e estado de sessão.
- **US-39-02:** troca mostra “Validando…” e só promove o novo contexto após retorno;
  filtros/seleções da página são remontados sob o contexto confirmado.

## Evidência

- `ContextSelector` usa `aria-live`, estado pendente e mensagem de recusa.
- Fixture alternativa de leitura demonstra escopo e bloqueio de `/aprovacoes`.
- Tabela de produtos usa identificadores estáveis e não confunde ausência de dado com
  zero.
- `npm run build`: sucesso.
- `npm test -- --run`: sucesso, 2 testes passando.

## Revisão própria

Sem segredo no bundle/fixtures; não há chamada externa nem confirmação otimista.
Estados loading/empty/error/stale/forbidden, foco visível e navegação por teclado estão
representados pelos componentes compartilhados. O bloqueio real de escopo e revogação
precisa ser reaplicado pelo servidor antes do aceite de integração.
