# Worker UI — comparação operacional de relatórios

## Escopo

US-21-03 (SPEC-21): comparar períodos e limitações usando o endpoint server-authoritative `POST /api/reports/compare`.

## Implementado

- `ApiClient.compareReports` envia contexto autorizado, `report_id`, período, observações base/atual, métrica e referências de evidência.
- Histórico de relatórios ganhou formulário explícito para observações JSON; não há valores de demonstração preenchidos automaticamente.
- Resultado preserva `status`, `coverage`, qualidade, limitações, referências e `causal_claim` retornados pelo servidor.
- Comparação local de metadados continua disponível para linhas, período, checksum e avisos, sem pretender substituir a análise operacional.
- Resultado inconclusivo é exibido como inconclusivo; a UI não soma moedas incompatíveis, não infere causalidade e não declara mutação externa.
- Falhas de leitura do histórico preservam itens anteriores como `stale` e permitem atualização.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       43 passed (43)

npm run build
tsc -b && vite build
✓ built
```

O teste de cliente cobre envelope contextual, referências, normalização de cobertura/limitações e resultado inconclusivo.

## Limites

Não houve smoke test de navegador real nem comparação end-to-end com métricas persistidas nesta sessão. O operador precisa fornecer observações JSON e evidências existentes; o backend permanece autoridade para compatibilidade e escopo.
