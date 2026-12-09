# Worker UI · aprovação e prévia de relatórios

**Data:** 8 de dezembro de 2026  
**Status:** fluxos conectados ao servidor, sem publicação Amazon.

## Aprovações

- A comparação recebe a revisão clicada na fila; não existe mais fallback
  silencioso para a proposta de demonstração.
- Valores `before`/`after` com arrays ou objetos são renderizados como JSON
  legível; o modal recebe foco e fecha com Escape.
- Revisores/administradores veem a aprovação somente para rascunhos. O cliente
  combina o papel da sessão com `can_decide=true` retornado pelo servidor. O
  cliente chama `POST /api/proposals/{id}/approve` com contexto, `revision_id`
  e `payload_hash`; o servidor revalida competência, contexto e revisão.
- O resultado informa que a decisão não publica nada na Amazon.
- Timeout/falha retryable mantém a decisão como desconhecida e bloqueia nova
  submissão até recarregar o estado.
- A página de aprovações consulta histórico persistido e permite revogação
  somente para reviewer/admin, revisão atual aprovada e motivo informado.
- A autorização de despacho da revisão aprovada pode ser revalidada sem executar
  ação externa; divergência permanece erro do servidor.
- O fluxo de execução assistida preserva versão/status e exige reconciliação;
  `unknown` continua desconhecido e não vira sucesso local.

## Prévia de relatório

- A tela chama `POST /api/reports/preview` antes da importação e mostra checksum,
  período, avisos e até dez primeiras linhas.
- Alterar o conteúdo invalida a prévia. A importação só habilita com checksum
  vigente e envia `expected_checksum`.
- Respostas `duplicate` exibem zero linhas novas e preservam a evidência existente.

## Evidência

- `npm run build`: sucesso.
- `npm test -- --run`: 2 arquivos / 27 testes passando.
- Testes verificam proposta selecionada via cliente de aprovação, hash/contexto,
  preview, checksum, período objeto e duplicata.

## Pendências

- Smoke browser não executado porque não há navegador controlável disponível.
- O aceite externo continua condicionado ao servidor e à persistência reais;
  nenhuma credencial ou publicação Amazon é acionada pela UI.
