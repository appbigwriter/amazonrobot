# Worker agents — histórico de retenção de evidências (SPEC-04/SPEC-42)

## Objetivo

Tornar as transições de retenção auditáveis e idempotentes, preservando o
isolamento por operação e sem transformar o histórico em acesso ao conteúdo
armazenado.

## Entregas

- `src/team_amazon/evidence.py`: `EvidenceLifecycleEvent` e
  `EvidenceStore.get_evidence_lifecycle` registram `active → archived →
  discarded` com evento, instante, motivo e estados anterior/seguinte.
- `request_discard` agora é idempotente para itens já descartados e não cria
  eventos duplicados; `archive` só registra transição real.
- `tests/test_evidence_contracts.py`: cobertura das três transições, repetição
  segura, escopo estrangeiro e validação de IDs.

## Histórias cobertas

- US-04-04: gerir ciclo de ativos e retenção sem reativação implícita.
- US-04-05: manter histórico de lifecycle para auditoria operacional.
- PRD-RF-42/44: recuperar situação e histórico correlacionável sem conteúdo.

## Verificação

```text
python -m pytest -q tests/test_evidence_contracts.py
16 passed in 0.14s

python -m pytest -q tests/test_evidence_contracts.py tests/test_onboarding_flow.py tests/test_diagnostic_review.py tests/test_case_learning.py tests/test_case_lifecycle.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py
108 passed in 0.39s
```

## Limitações e autorização

O histórico é local/in-memory e deve ser persistido transacionalmente pelo
serviço raiz antes de produção. Não há endpoint novo neste slice; autorização
de papel, retenção legal, restauração administrativa e Postgres/Supabase
continuam fora do módulo. Nenhuma credencial ou integração externa foi usada.
