# UI propostas — status e recuperação de foco

## Entrega

- O comparador apresenta status de proposta com rótulos em português (`Rascunho`, `Aprovada`, `Rejeitada`, `Ajustes solicitados` etc.), mantendo estados desconhecidos neutros.
- Mensagens de decisão e de anexação recebem foco após atualização, erro ou confirmação; o loop de foco e Escape do diálogo existente permanecem preservados.
- Anexos continuam limitados a evidências já persistidas e disponíveis; nenhuma publicação externa é executada.

## Evidências

- Teste de domínio cobre estado de ajustes solicitados, aprovado e desconhecido.
- `npm test -- --run` e `npm run build` executados após a alteração.

## Limites

- Smoke test de navegador permanece pendente neste ambiente.
