# UI ciclo de casos — estados e foco

## Entrega

- Estados do caso e transições são rotulados em português; status desconhecido permanece neutro e não habilita ações implícitas.
- O detalhe recebe foco após consulta/transição, enquanto conflito 409 e erros recebem foco recuperável.
- Timeline do caso usa os rótulos de resultado de auditoria já normalizados; transições continuam usando versão e permissão server-authoritative.

## Evidências

- Teste de domínio cobre caso desconhecido e concluído.
- `npm test -- --run` e `npm run build` executados após a alteração.

## Limites

- Smoke test de navegador permanece pendente neste ambiente.
