# Worker UI · importação de relatórios normalizados

**Data:** 8 de dezembro de 2026  
**Status:** fluxo de importação conectado ao contrato HTTP do API worker.

## Entregue

- A rota “Relatórios e histórico” agora oferece importação real por
  `POST /api/reports/import`, enviando `context`, `csv_text` e `name`.
- O operador pode carregar arquivo CSV UTF-8 de até 5 MB ou colar o conteúdo
  no editor. O limite é aplicado às duas formas e o arquivo ainda não é enviado
  ao ser selecionado.
- A tela explica que o formato é normalizado e não aceita diretamente exportação
  bruta da Amazon. O exemplo usa somente marcadores (`<SKU>`, `<SESSIONS>`, etc.),
  sem criar dados fictícios.
- São exibidos loading, erro/retry, quantidade de linhas, período, `evidence_id`,
  avisos e linha/código quando o contrato retornar essas informações.
- Após importação com status `imported`, o dashboard é recarregado; métricas
  retornadas pelo servidor mostram cobertura parcial quando o contrato informa
  `coverage` ou `note`.
- O cliente normaliza erros HTTP aninhados e preserva linha/código para feedback
  operacional, sem exibir credenciais ou variáveis de ambiente.

## Evidência

- `npm run build`: sucesso (`vite 8.4.2`).
- `npm test -- --run`: 2 arquivos / 12 testes passando.
- Teste adicionado verifica envelope, contexto, nome, CSV e resposta
  `evidence_id`/`rows_count`/`period`/`warnings`.

## Pendências

- A execução integrada depende do API worker publicar `/api/reports/import` e
  incluir métricas pós-importação no dashboard. Nenhuma chamada real foi feita
  neste ambiente.
- Smoke visual não foi possível porque não havia navegador controlável exposto
  ao ambiente CUA.
