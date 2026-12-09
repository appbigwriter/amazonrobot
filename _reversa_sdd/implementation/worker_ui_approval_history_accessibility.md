# UI histórico de aprovação — estados e foco

## Entrega

- Decisões persistidas são rotuladas como aprovada, revogada, rejeitada, ajustes solicitados ou desconhecida; código desconhecido não vira aprovação.
- Histórico recebe foco após atualização; erro, empty e retorno da revalidação de despacho recebem foco recuperável.
- Revalidação e revogação continuam sujeitas ao servidor, papel autorizado e revisão atual; nenhuma publicação externa é feita.
- Offline, a proposta não exibe decisões antigas como atuais: o histórico fica vazio e o aviso de conexão recebe foco.
- A invalidação e a chave idempotente usam conta, marketplace e operação do contexto, evitando revogação ou leitura reaproveitada entre escopos com o mesmo ID.

## Evidências

- Teste de domínio cobre decisão desconhecida e aprovada.
- `npm test -- --run`: 69 testes aprovados em 2 arquivos; `npm run build`: TypeScript e Vite concluídos com sucesso.

## Limites

- Smoke test de navegador permanece pendente neste ambiente.
