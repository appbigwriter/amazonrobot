# Worker agents — revisão diagnóstica versionada (SPEC-13 / SPEC-25)

## Objetivo

Preparar um diagnóstico que separe fatos observados, hipóteses e lacunas antes
de qualquer despacho. Resolver uma hipótese exige evidência já vinculada ao
review e revisão otimista; não há promessa de vendas nem execução de ação.

## Entregas

- `src/team_amazon/diagnostic_review.py`
  - `prepare_review`: exige contexto de operação/conta/marketplace, preserva
    valor/período/origem dos fatos e retorna `waiting_data` quando falta fonte;
  - `resolve_hypothesis`: valida versão, evidência vinculada e classificação
    `confirmed`/`discarded`/`inconclusive`, mantendo status agregado explícito;
  - eventos correlacionados `DiagnosticReviewPrepared` e `HypothesisResolved`.
- `tests/test_diagnostic_review.py`: cinco cenários de facts/hipóteses,
  lacuna de evidência, resolução, inconclusão, concorrência e contexto inválido.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-13-02 Relacionar hipóteses e evidências | reforçado | fatos sem fonte ficam aguardando; hipótese confirmada só aceita evidência vinculada. |
| US-25-03 Resolver divergências e lacunas | implementado para revisão | estados inconclusivo/descartado/confirmado e missing data permanecem rastreáveis. |
| US-25-04 Concluir com verificação | preparado para integração | revisão versionada e eventos auditáveis; persistência/dispatch ficam na raiz. |

## Verificação

```text
python -m pytest -q tests/test_diagnostic_review.py
5 passed in 0.05s
```

## Limites e autorização

- Nenhuma fonte externa, Amazon, Supabase, LLM ou credencial foi acessada.
- O módulo não infere tráfego, vendas ou políticas; apenas preserva fatos
  fornecidos e exige referências presentes no próprio review.
- API/persistência raiz deve aplicar autorização, escopo, transação e ligação
  dos IDs a evidências reais antes de expor o resultado.
