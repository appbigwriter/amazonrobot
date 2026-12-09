# Worker agents — contradições no diagnóstico (SPEC-13 / SPEC-25)

## Objetivo

Detectar fatos divergentes sem escolher um valor silenciosamente. A revisão
fica aguardando enquanto houver conflito; uma resolução explícita registra fato
selecionado, justificativa e evidência, preservando todas as fontes originais.

## Entregas

- `src/team_amazon/diagnostic_review.py`
  - detecção de valores divergentes por atributo e IDs de fatos duplicados;
  - bloqueio de confirmação de hipótese enquanto conflito está `unresolved`;
  - `resolve_contradiction`: exige fato participante, justificativa, evidência
    vinculada e versão; marca resolução sem remover os fatos.
- `tests/test_diagnostic_review.py`: sete cenários de espera por conflito,
  bloqueio de confirmação, resolução auditável, evidência ausente e ID inválido.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-13-02 Relacionar hipóteses e evidências | reforçado | contradições são pendências explícitas; fontes e valores permanecem acessíveis. |
| US-25-03 Resolver divergências e lacunas | implementado para revisão | resolução versionada exige justificativa/evidência e não faz merge silencioso. |

## Verificação

```text
python -m pytest -q tests/test_diagnostic_review.py
7 passed in 0.08s
```

## Limites e autorização

- Nenhuma fonte externa, Amazon, Supabase, LLM ou credencial foi acessada.
- O módulo não decide qual fonte é verdadeira: registra a decisão humana e
  referências fornecidas, deixando validação de autoridade para a integração.
- API/persistência raiz deve aplicar escopo, autorização, transação e retenção
  das versões dos fatos/conflitos.
