# Worker UI — metadados e entrega de exportação

## Escopo

US-21-04 (SPEC-21): entregar um snapshot de execuções somente depois de o servidor confirmar o escopo e os metadados do export autorizado.

## Implementado

- `ApiClient.getExecutionExportMetadata` consulta `GET /api/exports/{export_id}/metadata` no contexto ativo e normaliza checksum, expiração, schema, quantidade e cobertura.
- O painel de execução cria o snapshot com idempotência, lê os metadados antes do payload e bloqueia o download se o identificador/checksum mudar.
- Snapshot expirado ou com expiração ausente/inválida não é baixado; a UI orienta gerar uma nova exportação e não apresenta o payload como entregue.
- A mensagem de sucesso informa quantidade, cobertura e expiração retornadas pelo servidor, sem declarar publicação externa.
- Histórico de relatórios continua limitado a metadados do contexto autorizado e preserva estado `stale` quando o readback falha.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       41 passed (41)

npm run build
tsc -b && vite build
✓ built
```

O teste de cliente cobre a ordem create → metadata → payload, o escopo `account_id` e a normalização de checksum/cobertura/item count.

## Limites

Não foi executado smoke test em navegador real nesta sessão. O download continua sendo um download local assistido pelo navegador; não há publicação automática na Amazon nem exposição de credenciais.
