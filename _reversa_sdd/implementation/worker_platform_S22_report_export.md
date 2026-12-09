# Worker Platform S22 — exportação autorizada de relatório

## Escopo

Fechada a fatia US-21-04: relatórios agora podem ser exportados pelo job
persistente existente, com contexto servidor, redaction, checksum,
idempotência, expiração e revalidação de acesso no download.

## Entrega

- `WorkerPlatform.create_report_export` exige `report_id` e período, valida o
  contexto informado contra operation/account/marketplace e redige campos
  sensíveis antes de persistir.
- Nova rota autenticada `POST /api/exports/reports`; o job usa
  `team_amazon.report_export.v1`, TTL limitado e o mesmo controle de
  idempotência dos demais exports.
- Download e metadados continuam revalidando contexto no servidor; exportação
  expirada retorna 410 e contexto estrangeiro retorna 403.
- Payload inclui contexto, definições de cobertura/causalidade e relatório;
  nenhuma ação externa é realizada.

## Testes e verificação

- `python -m pytest -q tests/test_report_export_api.py` — **1 passed** (API,
  redaction, idempotência, contexto, metadata e expiração).
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou; apenas avisos de normalização LF/CRLF.

## Limites

O job persiste snapshot JSON contextual, não gera contabilidade oficial nem
garante disponibilidade de fonte externa. O download é temporário e requer
autorização vigente no momento de acesso.
