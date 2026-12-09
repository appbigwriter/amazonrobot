# Worker UI · S03

**Status:** concluído no escopo de componentes/contratos de UI; integração de domínio
continua pendente.

## Stories cobertas

- **US-09-02/03/04:** `MetricCard`, `DataTable`, `VersionComparator` e `StateView`
  registram qualidade, origem, antes/depois, revisão, evidências, bloqueio por
  competência e recuperação por bloco.
- **US-39-03/04:** `acceptContextResponse` rejeita `requestId` antigo; o seletor
  anuncia validação/recusa e nunca promove intenção sem confirmação.
- **US-40-01/02:** `metricDisplay` preserva zero válido e exibe ausência como
  “Indisponível”; `comparisonAllowed` bloqueia períodos, definições ou fontes
  incompatíveis.
- **US-41-01:** tabela usa IDs estáveis e o contrato `uniqueRowIds` detecta
  duplicação antes de seleção.

## Evidência

- `npm run build`: sucesso.
- `npm test -- --run`: sucesso, 1 arquivo / 4 testes passando.
- Estados loading, empty, error, stale, forbidden e partial estão tipados/renderizados;
  texto e status acompanham a cor.

## Lacunas objetivas

Ainda não há adaptador para respostas SPEC-05, cursor de API ou autorização real;
download, decisão e troca de contexto permanecem demonstração local. O teste visual
com leitor de tela precisa ser executado quando o backend e o ambiente de browser
estiverem disponíveis.
