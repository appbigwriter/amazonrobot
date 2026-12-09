# Worker agents — revalidação no follow-up de recorrência (SPEC-06/SPEC-13)

## Objetivo

Evitar planejar follow-up com prova que foi arquivada ou descartada depois do
registro da recorrência. O follow-up continua sendo apenas planejamento, sem
reabrir caso ou criar tarefa.

## Entregas

- `src/team_amazon/case_lifecycle.py`: `prepare_recurrence_follow_up` aceita
  `strict_evidence=True`; antes de criar o follow-up revalida todos os vínculos
  da recorrência no caso atual.
- `tests/test_case_lifecycle.py`: cobertura de retenção alterada entre o
  registro e o follow-up, além do caminho ativo válido.

## Histórias cobertas

- US-06-04: follow-up de recorrência requer evidência ainda utilizável.
- US-13-02: lifecycle não mantém implicitamente prova arquivada/descartada.

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
31 passed in 0.13s

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
138 passed in 0.38s
```

## Limitações e autorização

O modo estrito é opt-in para compatibilidade; o serviço raiz deve habilitá-lo
em follow-ups autorizados e persistir a auditoria. O método não reabre caso,
não despacha tarefas e não acessa integrações externas.
