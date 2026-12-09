# Worker UI — histórico de relatórios e timeline

## Escopo

Incremento SPEC-21 usando os contratos existentes `GET /api/reports/history`, `GET /api/audit` e `GET /api/audit/{event_id}`. O servidor mantém isolamento de contexto, redaction e autorização.

## Implementado

- `ApiClient.reportHistory` normaliza evidência, arquivo, checksum, período, linhas, cobertura, warnings e coleta.
- `/relatorios` exibe histórico persistido separado da importação, com empty/error/retry/loading e cobertura parcial explícita.
- `ApiClient.auditPage` envia filtros e preserva `next_cursor` opaco; não expõe cursor como dado de domínio.
- `ApiClient.auditDetail` consulta evento contextual e preserva referências autorizadas retornadas pelo servidor.
- `/configuracoes` exibe timeline com filtros server-side, carregamento incremental e detalhe seguro do evento.
- Metadados são renderizados como JSON textual; nenhuma referência é transformada em URL privilegiada.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       26 passed (26)

npm run build
tsc -b && vite build
✓ built
```

## Limites

Exportação de relatório, filtros de período e smoke browser permanecem pendentes; o frontend não inventa arquivos nem eventos ausentes.
