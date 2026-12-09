# Worker agents — diff verificável de listing (SPEC-28 / SPEC-30)

## Objetivo

Adicionar uma camada standalone para transformar pacote validado em proposta
versionada, com evidência por campo, controle otimista de `base_version` e
verificação posterior. Nenhum conteúdo é publicado.

## Entregas

- `src/team_amazon/listing_diff.py`
  - `prepare_listing_proposal`: reutiliza validação de pacote, exige
    `proposal_id` e base esperada, reúne evidências de campo/claim e retorna
    `ready_for_review`, `waiting_data` ou `blocked` para base stale.
  - `verify_listing_result`: compara releitura posterior, base e valores
    observados; separa `verified`, `stale` e `not_confirmed`.
- `tests/test_listing_diff.py`: 6 cenários de proposta, evidência ausente,
  base desatualizada, diff vazio e verificação posterior.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-28-02 Validar atributos/restrições | implementado para revisão | pacote inválido ou sem evidência permanece pendente através do validador existente. |
| US-28-04 Preparar correção/conferir resultado | implementado para revisão | diff com referências, base otimista e verificação posterior sem assumir aceite. |
| US-30-03/04 Revisar conteúdo e preparar pacote | implementado para revisão | conflito, claims sem fonte e regras indisponíveis bloqueiam proposta/publicação. |

## Verificação

```text
python -m pytest -q tests/test_listing_diff.py
6 passed in 0.06s

Regressão de agentes/domínios/orquestrador:
220 passed in 0.67s
```

## Revisão de autorização e limites

- Nenhuma API Amazon, Supabase ou credencial foi usada; `external_publication`
  permanece `not_executed`.
- Base alterada após preparação não é sobrescrita; exige revalidação.
- Campo sem evidência, claim conflitante ou pacote sem mudanças fica pendente,
  sem inventar conteúdo ou publicar.
- Persistência de propostas, aprovação humana e executor/reconciliação continuam
  responsabilidade da integração raiz.
