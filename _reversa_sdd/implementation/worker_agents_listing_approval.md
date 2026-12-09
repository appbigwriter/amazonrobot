# Worker agents — aprovação versionada de listing (SPEC-15 / US-15-03)

## Objetivo

Fechar o gate local entre comparação de versão e handoff assistido: uma
aprovação humana precisa ficar vinculada à revisão e ao conteúdo material que
foi comparado. Alteração posterior não pode reutilizar autorização anterior.

## Entregas

- `src/team_amazon/listing_actions.py`
  - `approve_listing_proposal`: exige revisão atual, ausência de pendências,
    evidência por mudança e registra aprovador, autorização e fingerprint
    SHA-256 do payload material;
  - `prepare_assisted_publication`: revalida revisão/fingerprint antes do
    handoff; material alterado retorna `approval_invalidated`;
  - mudanças/rejeição limpam metadados de aprovação para impedir reuso.
- `tests/test_listing_actions.py`: aprovação idempotente, handoff aprovado,
  alteração material, conflito de revisão e ausência de evidência.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-15-03 Comparar e submeter versão | implementado para revisão | aprovação é vinculada à versão e fingerprint; pacote pendente ou sem evidência não pode ser aprovado. |
| US-15-04 Acompanhar publicação/confirmação | integrado ao gate | handoff continua assistido e `external_mutation=not_executed`; reconciliação permanece responsável por confirmação posterior. |

## Verificação

```text
python -m pytest -q tests/test_listing_actions.py tests/test_publication_reconciliation.py
17 passed in 0.09s
```

## Revisão de autorização e limites

- Nenhuma API Amazon, Supabase ou credencial foi acessada; o módulo só devolve
  cópia de estado e não envia conteúdo.
- A autorização é revalidada contra `revision` e fingerprint; conflito ou
  alteração material falha fechado. Repetição idêntica da aprovação é segura.
- Persistência transacional, identidade do aprovador, autorização real no
  servidor e executor/reconciliação continuam responsabilidade da integração
  raiz. A função não garante publicação, apenas prepara handoff assistido.
