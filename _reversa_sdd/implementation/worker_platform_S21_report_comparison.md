# Worker Platform S21 — comparação de relatórios contextualizada

## Escopo

Fechada a fatia US-21-03 como endpoint de leitura: comparação de métricas
reutiliza o contrato determinístico existente, reaplica contexto no servidor,
recusa evidência fora do escopo e mantém limitações/ausência de causalidade.

## Entrega

- `WorkerPlatform.compare_reports` valida que todas as referências de evidência
  pertencem ao contexto operation/account/marketplace antes de calcular.
- Nova rota autenticada `POST /api/reports/compare`, com períodos, baseline,
  atual, métrica, confundidores e referências explícitas.
- Erros de evidência fora do escopo retornam 403 (`evidence_scope_denied`);
  moedas incompatíveis retornam comparação inconclusiva sem somar valores.
- Resultado mantém `coverage`, `limitations`, `causal_claim=False` e
  `external_mutation=False`.

## Testes e verificação

- `python -m pytest -q tests/test_result_reports.py` — **7 passed**.
- `python -m pytest -q tests/test_report_compare_api.py` — **1 passed** (API,
  autenticação, evidência contextual e moeda incompatível).
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou; avisos LF/CRLF são apenas normalização do
  checkout.

## Limites

O endpoint não inventa métricas, não faz conversão cambial e não afirma
causalidade. Exportação e download continuam sujeitos ao job com expiração e
à revalidação de autorização existentes.
