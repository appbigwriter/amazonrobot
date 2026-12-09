# UI histórico de aprovação — estados e foco

## Entrega

- Decisões persistidas são rotuladas como aprovada, revogada, rejeitada, ajustes solicitados ou desconhecida; código desconhecido não vira aprovação.
- Histórico recebe foco após atualização; erro, empty e retorno da revalidação de despacho recebem foco recuperável.
- Revalidação e revogação continuam sujeitas ao servidor, papel autorizado e revisão atual; nenhuma publicação externa é feita.

## Evidências

- Teste de domínio cobre decisão desconhecida e aprovada.
- `npm test -- --run` e `npm run build` executados após a alteração.

## Limites

- Smoke test de navegador permanece pendente neste ambiente.
