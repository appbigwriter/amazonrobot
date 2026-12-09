# Worker agents — concorrência em mutações auxiliares (SPEC-06 / SPEC-13)

## Objetivo

Impedir que criação de tarefa, vínculo de evidência ou fundamento sobrescreva
uma versão mais nova do caso. O parâmetro de versão é opcional para manter
compatibilidade local, mas quando informado falha fechado em conflito.

## Entregas

- `src/team_amazon/case_lifecycle.py`
  - `add_case_task`, `record_finding` e `link_case_evidence` aceitam
    `expected_version` e validam `concurrent_update`/versão inválida;
  - incremento de versão existente permanece intacto e sem efeito externo.
- `tests/test_case_lifecycle.py`: vinte e quatro cenários, incluindo checks
  otimistas em cada mutação auxiliar.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-06-01/02 Abrir caso e distribuir tarefas | reforçado | tarefa não é anexada sobre versão obsoleta. |
| US-13-02 Relacionar hipóteses/evidências | reforçado | vínculo/fundamento recusam atualização concorrente. |

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
24 passed in 0.09s
```

## Limites e autorização

- Nenhum banco, Amazon, Supabase, credencial ou executor foi acessado.
- Persistência raiz deve preferir sempre fornecer a versão esperada e executar
  a checagem na mesma transação; omissão é apenas compatibilidade do contrato.
