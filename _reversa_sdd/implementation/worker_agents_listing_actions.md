# Worker agents — revisão e publicação assistida de listings (SPEC-15 / SPEC-08)

## Objetivo

Adicionar comandos locais para solicitar ajustes, rejeitar propostas e preparar
handoff assistido, sem apagar evidência, reaproveitar aprovação material ou
publicar na Amazon.

## Entrega

- `src/team_amazon/listing_diff.py` agora inicia proposta na revisão 1 com
  histórico mínimo.
- `src/team_amazon/listing_actions.py`:
  - `request_listing_changes`: exige revisão/revisor/motivos, cria nova revisão,
    limpa `approval_ref` e registra evidências necessárias;
  - `reject_listing_proposal`: preserva histórico e motivo, sem publicação;
  - `prepare_assisted_publication`: exige proposta revisável, autorização
    correspondente, escopo, evidências e correlação; retorna `pending_external`,
    `not_sent`, `verify_after=True`, sem executar mutação.

## Stories cobertas

| Story | Status local | Evidência |
|---|---|---|
| US-15-03 Comparar/submeter versão | implementado para revisão | ajuste/rejeição versionados e aprovação invalidada. |
| US-15-04 Acompanhar publicação | preparado para integração | handoff assistido separado de envio e confirmação posterior. |
| US-08-02 Autorizar execução | preparado para integração | autorização exata, escopo, ator e correlação obrigatórios. |

## Verificação

```text
python -m pytest -q tests/test_listing_actions.py tests/test_listing_diff.py
12 passed in 0.09s

Regressão de agentes/domínios/orquestrador:
249 passed in 0.92s
```

## Revisão de segurança e limites

- Revisão stale gera `proposal_revision_conflict`; aprovação não sobrevive a
  alteração material.
- Handoff nunca envia conteúdo nem afirma publicação: `publication_status` é
  `not_sent`, `external_publication` permanece `not_executed`.
- Persistência, autorização no servidor, executor assistido e reconciliação de
  confirmação continuam responsabilidade do root.
