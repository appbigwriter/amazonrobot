# Worker UI — timeline auditada do caso

## Escopo

Extensão do ciclo de casos em `/equipe` usando `GET /api/audit` filtrado por `object_type=case`, com filtragem local pelo caso selecionado.

## Implementado

- Timeline carregada junto ao detalhe do caso, sem bloquear a leitura do caso quando a timeline falha.
- Exibe ação, resultado, data e ator dos eventos retornados.
- Estados loading, vazio e indisponível permanecem explícitos.
- Troca de caso/contexto limpa a timeline anterior antes da nova consulta.
- Transições continuam usando versão do caso e autorização server-authoritative.
- Detalhe e timeline usam a chave contextual completa para invalidar leituras ao trocar conta ou marketplace; nenhuma resposta tardia de outro escopo substitui o caso atual.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       69 passed (69)

npm run build
tsc -b && vite build
✓ built
```

## Limites

O endpoint atual oferece paginação/filtros por tipo, não filtro server-side por `object_id`; a UI filtra os primeiros eventos retornados e sinaliza ausência/indisponibilidade. Smoke browser permanece pendente.
