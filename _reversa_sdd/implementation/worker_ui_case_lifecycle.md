# Worker UI — ciclo de vida de casos

## Escopo

Incremento SPEC-13 usando os contratos existentes `GET /api/cases/{case_id}` e `POST /api/cases/{case_id}/transition`. O servidor continua autoridade sobre contexto, papel, versão, transição e verificação.

## Implementado

- `ApiClient.caseDetail` e `transitionCase` normalizam relato, hipótese, estado, versão e verificação.
- `/equipe` ganhou painel de ciclo de casos com seleção, carregamento, detalhe persistido e estados vazio/erro/retry.
- Botões são derivados das transições permitidas pelo workflow; operador/admin é necessário para mutar.
- Conclusão sem `verified` é bloqueada antes do envio e o servidor ainda recebe `evidence=true` apenas quando a verificação persistida existe.
- Conflito 409 informa que a versão mudou e solicita atualização, sem estado visual otimista.
- Troca de lista preserva caso selecionado quando ainda existe e limpa detalhe ao trocar caso/contexto.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       23 passed (23)

npm run build
tsc -b && vite build
✓ built
```

## Limites

Timeline imutável, reabertura auditada e smoke browser ainda dependem de capacidades/ambiente não disponíveis; nenhum evento ou transição é simulado no cliente.
## Slice US-13-03 — plano e bloqueios

- O detalhe do caso agora explicita a próxima ação retornada pelo servidor e diferencia bloqueio sem próxima ação informada de acompanhamento normal.
- Nenhum bloqueio ou resultado é inventado quando o contrato não fornece `next_action`.

Evidência: `npm test -- --run` (73 testes), `npm run build` (passou). A validação browser/API live continua pendente.
