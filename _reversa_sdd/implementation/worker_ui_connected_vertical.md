# Worker UI · vertical conectado por API

**Data:** 8 de dezembro de 2026  
**Status:** UI integrada ao contrato HTTP interno; dependente do API worker para
execução em ambiente integrado.

## Fluxo entregue

1. Estado inicial é offline/empty; fixtures não aparecem automaticamente.
2. Usuário opta explicitamente por demonstração local ou digita um token de
   autoridade na tela. O token é enviado em memória a `POST /api/session`, nunca
   vem de env, não é salvo e não vai para o bundle.
3. A sessão resolve contextos autorizados e `GET /api/dashboard` carrega métricas,
   produtos, evidências, casos, tarefas e propostas persistidos.
4. Produtos podem ser listados/cadastrados (`GET/POST /api/products`) e importados
   pelo conector autorizado (`POST /api/amazon/import`) com loading, contagem, erro e
   refresh.
5. Diagnóstico chama `POST /api/diagnostics/run` com `context`, `specialty`,
   `payload.product_id/objective` e `command_id`, exibindo fatos, hipóteses, lacunas,
   tarefas e propostas retornadas sem inventar conclusão.
6. Conversa chama `POST /api/conversation` com `message`/`command_id`; offline ou
   demonstração comunica “não enviado”, e o backend retorna identificadores honestos.
7. Studio chama `POST /api/products/{id}/listing-draft` com `idempotency_key`, exibe
   `draft` aninhado, warnings/lacunas e cópia local; publicação não está disponível.
8. Cadastro de produto invalida a intenção idempotente ao trocar o escopo autorizado,
   evitando submeter ou confirmar campos de outra conta/marketplace.
9. Conversa limpa a intenção pendente por escopo contextual antes de aceitar novas
   perguntas, mantendo o mesmo UUID somente durante retry da pergunta atual.

## Evidência

- `npm ci --no-audit --no-fund`: sucesso após encerrar o servidor Vite que mantinha
  o binário nativo aberto.
- `npm run build`: sucesso com versões pinadas do lockfile.
- `npm test -- --run`: 2 arquivos / 69 testes passando.
- Testes API verificam token apenas no login, Authorization por sessão, modo offline,
  envelopes exatos de diagnóstico/conversa e deduplicação local.

## Dependências/pendências

- API worker precisa disponibilizar os endpoints acima no mesmo origin/proxy `/api`.
- Smoke visual não foi executado porque nenhum navegador controlável estava exposto
  ao ambiente CUA; o bloqueio não afeta build/testes.
- Nenhuma credencial Amazon aparece na UI; importação usa somente conector server-side.
