# Worker UI — exportação da comparação operacional

## Escopo

Complemento de US-21-02/03/04: entregar localmente o resultado já gerado pelo servidor, com escopo e limitações preservados.

## Implementado

- O resultado de `POST /api/reports/compare` pode ser exportado como JSON local.
- O arquivo inclui contexto autorizado, período, relatório, métrica, qualidade, comparação, cobertura, limitações, referências, `causal_claim` e `external_mutation`.
- Nome do arquivo é derivado de conta, marketplace e ID retornado, com sanitização; nenhum conteúdo bruto ou segredo é incluído.
- Estados de preparação, sucesso e bloqueio do navegador são explicitamente informados.

## Evidências

```text
npm test -- --run
Test Files  2 passed (46 tests passed)

npm run build
tsc -b && vite build
✓ built
```

Teste unitário cobre payload exportado, limitações e nome contextualizado.

## Limites

O download nativo e o fluxo end-to-end com dados reais continuam sem smoke test de navegador. A autorização do arquivo depende da revalidação server-side anterior à geração da comparação.
