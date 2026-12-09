# Worker UI — exportação da comparação operacional

## Escopo

Complemento de US-21-02/03/04: entregar o resultado já gerado pelo servidor, com escopo e limitações preservados.

## Implementado

- O resultado de `POST /api/reports/compare` é enviado a `POST /api/exports/reports` com idempotência e contexto autorizado.
- Antes do download, a UI lê metadados do export, valida ID/checksum/expiração e só então busca o payload; revogação/expiração bloqueia a entrega.
- O arquivo server-side inclui contexto autorizado, período, relatório, métrica, qualidade, comparação, cobertura, limitações, referências, `causal_claim` e `external_mutation`.
- Nome do arquivo é derivado do ID retornado pelo servidor; nenhum conteúdo bruto ou segredo é incluído.
- Estados de preparação, sucesso e bloqueio do navegador são explicitamente informados.

## Evidências

```text
npm test -- --run
Test Files  2 passed (47 tests passed)

npm run build
tsc -b && vite build
✓ built
```

Teste de cliente cobre envelope de exportação, idempotência, escopo e metadados; teste de domínio cobre serialização contextualizada.

## Limites

O download nativo e o fluxo end-to-end com dados reais continuam sem smoke test de navegador. A autorização é revalidada pelo servidor na criação e leitura do export.
