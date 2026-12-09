# Worker agents — resultado e aprendizado de caso (SPEC-25 / US-25-04)

## Objetivo

Consolidar resultado verificado, evidências, limitações, próximo
acompanhamento e aprendizado sem transformar aceite de envio em sucesso.

## Entregas

- `src/team_amazon/case_learning.py`
  - `consolidate_case_result`: exige escopo, versão, evidência e follow-up;
    caso confirmado precisa estar concluído;
  - resultados `unknown`/`partial` permanecem `inconclusive`, adicionam
    limitação explícita e não emitem aprendizado afirmativo;
  - aprendizado confirmado exige declaração, escopo e referências presentes
    no resultado; nenhuma ação externa é executada.
- `tests/test_case_learning.py`: cinco cenários de resolução, resultado
  desconhecido/parcial, follow-up, evidência de aprendizado e concorrência.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-25-04 Concluir com verificação e aprendizado | implementado para revisão | encerramento fundamentado ou inconclusivo explícito; follow-up obrigatório. |
| US-13-04 Encerrar/reabrir com evidência | reforçado | somente caso concluído com evidência pode emitir resultado confirmado. |

## Verificação

```text
python -m pytest -q tests/test_case_learning.py
5 passed in 0.08s
```

## Limites e autorização

- Nenhuma Amazon, Supabase, credencial, LLM ou execução externa foi acessada.
- O aprendizado é uma declaração revisável, não regra automática nem garantia
  comercial; a integração raiz deve persistir versão, autorização e fontes.
- Resultado desconhecido requer acompanhamento e permanece fora de qualquer
  claim de resolução.
