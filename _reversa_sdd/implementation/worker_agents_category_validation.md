# Worker agents — validação de requisitos de categoria (SPEC-15 / SPEC-28)

## Objetivo

Consumir localmente um Product Type Definition já obtido pelo adaptador
read-only e validar valores de listing sem inventar defaults, sem descartar
campos desconhecidos e sem publicar.

## Entrega

`src/team_amazon/category_validation.py` expõe
`validate_category_fields(fields, schema, schema_version, source_ref, ...)`:

- exige marketplace, product type e proveniência do schema para status `ready`;
- diferencia `ready`, `pending` e `invalid`;
- verifica `required`, tipos JSON, enum, limites de string, arrays e objetos
  aninhados;
- marca campo desconhecido e schema ausente como pendência, sem inventar valor;
- rejeita tipos incompatíveis e números não finitos;
- retorna achados por campo, lacunas, versão/fonte e
  `external_mutation=not_executed`.

## Stories cobertas

| Story | Status local | Evidência |
|---|---|---|
| US-15-01 Editar com origem factual | implementado para revisão | validação exige schema/fonte/versão antes de prontidão. |
| US-15-03 Comparar/submeter versão | preparado para integração | pacote inválido ou pendente não recebe `publication_ready`. |
| US-28-02 Validar atributos/restrições | implementado para revisão | obrigatórios, tipo/enum/nested fields e desconhecidos possuem achado/lacuna. |

## Verificação

```text
python -m pytest -q tests/test_category_validation.py
8 passed in 0.07s

Regressão de agentes/domínios/orquestrador:
228 passed in 0.84s
```

## Segurança e limitações

- O schema é tratado como dado de leitura; não cria categoria, não envia
  listing e não altera autorização.
- Schema remoto ausente/sem acesso deve ser mantido como `pending` pelo chamador;
  esta função não tenta fallback universal.
- Persistência da validação, vínculo a proposta versionada e integração API
  permanecem responsabilidade do root.
