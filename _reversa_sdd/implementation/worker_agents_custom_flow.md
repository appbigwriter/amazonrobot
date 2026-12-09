# Worker agents — fluxo ponta a ponta Custom (SPEC-31)

## Objetivo

Fechar o contrato de teste assistido entre seleção do comprador e
especificação de produção, preservando dependências de custo, logística, regra
regional e transmissão.

## Entrega

`src/team_amazon/custom_flow.py` expõe `assess_custom_flow`:

- rejeita opções desconhecidas, não fabricáveis ou seleções inválidas;
- compara captura e produção usando o modelo validado e reprova campos perdidos;
- exige custo/lead time, `costs_validated`, `logistics_validated`, versão de
  regra e `production_handoff`;
- retorna `ready_for_review`, `pending` ou `invalid`, com lacunas específicas;
- nunca solicita ativação e sempre retorna `external_mutation=not_executed`.

## Stories cobertas

| Story | Status local | Evidência |
|---|---|---|
| US-31-02 Desenhar opções/restrições | implementado para revisão | seleção desconhecida e combinação não fabricável são rejeitadas. |
| US-31-03 Validar economia/atendimento | implementado para revisão | custos, prazo e logística ausentes bloqueiam avanço. |
| US-31-04 Testar comprador→produção | implementado para revisão | transmissão exata é conferida; campo perdido reprova fluxo. |

## Verificação

```text
python -m pytest -q tests/test_custom_flow.py
7 passed in 0.07s

Regressão de agentes/domínios/orquestrador:
235 passed in 0.78s
```

## Revisão e limites

- Dados são fixtures locais; nenhum pedido, conta Custom, fila de produção,
  Amazon ou Supabase foi acessado.
- `ready_for_review` não significa elegibilidade comercial nem ativação.
- Persistência/versionamento, autorização humana, integração logística real e
  execução de handoff permanecem responsabilidade do serviço raiz.
