# UI oferta e finanças — estados e foco

## Entrega

- O resultado econômico recebe foco e é anunciado após consulta/cálculo; erros, forbidden e ausência de estimativa recebem foco em mensagem recuperável.
- Status econômico é rotulado como estimativa, sem estimativa ou desconhecido; valores ausentes continuam “Indisponível” e não são convertidos em zero.
- Troca de produto/contexto continua limpando todos os custos e mantendo a moeda contextual sem FX implícito.
- Cargas e cálculos descartam respostas de produto/contexto anterior; resultados e mensagens server-side deixam de ser renderizados offline e o aviso recebe foco.

## Evidências

- Teste de domínio cobre estado econômico desconhecido e estimado.
- `npm test -- --run` e `npm run build` executados após a alteração.

## Limites

- Smoke test de navegador permanece pendente neste ambiente.
