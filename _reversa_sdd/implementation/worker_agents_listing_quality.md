# Worker agents — readiness de conteúdo/listing

## Stories atendidas

- `validate_listing_package` valida campos por marketplace/base version e
  mantém claims com `evidence_refs`; claim sem evidência ou em conflito vira
  pendência bloqueante.
- Regras de marketplace ausentes mantêm `publication_ready=false`; não há
  limites universais ou alegações inventadas.
- Assets distinguem `brief`, `produced` e `validated`, exigem autorização
  explícita e nunca apresentam briefing como ativo final. A+ solicitado sem
  elegibilidade confirmada permanece pendente.
- Diff por campo e `approved_version` impedem que uma alteração material seja
  coberta por revisão antiga. A saída é sempre `external_publication=
  not_executed` e exige autorização posterior.

## Arquivos e verificação

- `src/team_amazon/listing_quality.py`
- `tests/test_listing_quality.py`: pacote válido, claims sem fonte/conflito,
  regras/assets/A+, diff e aprovação, além de shapes inválidos.
- `python -m pytest -q tests/test_listing_quality.py` — **9 passed**.
- Regressão focada dos módulos trabalhados — **127 passed**.

## Limitações

O validador não chama OpenAI/Amazon, não confirma política de categoria e não
publica listing ou ativos. A confirmação de fatos, elegibilidade e execução
permanece responsabilidade do serviço autorizado.
