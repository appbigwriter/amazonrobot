# Worker agents — identidade e confiança do aprendizado (SPEC-25)

## Objetivo

Evitar declarações de aprendizado com confiança arbitrária ou duplicação
silenciosa. Cada item confirmado recebe identidade determinística baseada em
declaração, escopo e evidências.

## Entregas

- `src/team_amazon/case_learning.py`: confiança limitada a `observed`,
  `supported` ou `limited`; cada aprendizado inclui `learning_id` SHA-256
  estável; entradas inválidas falham fechado.
- `tests/test_case_learning.py`: sete cenários, incluindo IDs reproduzíveis e
  confiança inválida.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-25-04 Concluir com verificação e aprendizado | reforçado | aprendizado tem identidade estável, confiança bounded e referências. |
| US-21-03 Comparar resultados/limitações | reforçado | limitações e confiança não são convertidas em certeza arbitrária. |

## Verificação

```text
python -m pytest -q tests/test_case_learning.py
7 passed in 0.07s
```

## Limites e autorização

- Nenhuma fonte externa, Amazon, Supabase, credencial ou LLM foi acessada.
- ID determinístico não substitui deduplicação transacional no repositório;
  integração raiz deve tratar conflitos de identidade e escopo.
