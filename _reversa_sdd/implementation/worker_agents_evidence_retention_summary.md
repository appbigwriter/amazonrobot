# Worker agents — resumo de retenção por operação (SPEC-04/SPEC-42)

## Objetivo

Dar ao diagnóstico uma visão compacta dos ativos por estado e dos fatos que
deixaram de ser utilizáveis porque sua proveniência foi arquivada ou descartada,
sem misturar operações ou expor conteúdo bruto.

## Entregas

- `src/team_amazon/evidence.py`: `EvidenceStore.retention_summary` valida o
  escopo, conta `active`/`archived`/`discarded`, informa total de evidências,
  fatos com proveniência ativa e fatos bloqueados por retenção.
- `tests/test_evidence_contracts.py`: cobertura de contagens por operação,
  fatos bloqueados, operação estrangeira e erro de escopo inválido.

## Histórias cobertas

- US-04-04: reconhecer estado de retenção e impedir leitura de proveniência
  não ativa.
- US-04-05: suportar diagnóstico/auditoria de lifecycle por operação.
- PRD-RF-42/46: apresentar qualidade/limitações sem afirmar dados ausentes.

## Verificação

```text
python -m pytest -q tests/test_evidence_contracts.py
18 passed in 0.12s

python -m pytest -q tests/test_evidence_contracts.py tests/test_onboarding_flow.py tests/test_diagnostic_review.py tests/test_case_learning.py tests/test_case_lifecycle.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py
110 passed in 0.30s
```

## Limitações e autorização

O resumo é um contrato de domínio in-memory; o serviço raiz deve persistir e
autorizar a leitura no contexto correto. Não calcula retenção legal, não restaura
evidências, não retorna bytes e não acessa Amazon/Supabase ou credenciais.
