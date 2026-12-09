# Worker agents — ciclo verificável de casos (SPEC-06 / US-06)

## Objetivo

Contrato puro para abrir casos contextualizados, evitar duplicação por
comando/recorrência, distribuir tarefas em DAG, registrar fundamentos e
exigir verificação antes de concluir.

## Entregas

- `src/team_amazon/case_lifecycle.py`
  - `open_case`: exige operação/conta/marketplace, escopo, hipótese e
    correlação; cria `CaseCreated` e deduplica chave idempotente ou recorrência
    aberta no mesmo contexto;
  - `add_case_task`: exige responsável/critério, recusa dependências
    desconhecidas/cíclicas e deriva `ready`/`blocked`;
  - `record_finding`: mantém hipótese como não confirmada até evidência;
  - `transition_case`: aplica máquina de estados, versão otimista, motivo e
    `missing_completion_evidence` para impedir conclusão prematura.
- `tests/test_case_lifecycle.py`: seis cenários de abertura, deduplicação,
  DAG, fundamentos, transição com evidência e conflitos.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-06-01 Abrir caso com hipótese e escopo | implementado para revisão | contexto obrigatório, produtos/período/evidências, hipóteses não confirmadas e evento correlacionado. |
| US-06-02 Distribuir tarefas e dependências | implementado para revisão | responsável/critério obrigatórios, prontidão derivada e ciclos/IDs desconhecidos recusados. |
| US-06-03 Exigir transições e verificação | implementado para revisão | máquina de estados, versão concorrente e conclusão somente com evidência. |
| US-06-04 Priorizar e tratar recorrência | preparado para integração | fingerprint contextual deduplica recorrência aberta; priorização numérica permanece no motor existente. |

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
6 passed in 0.11s

python -m pytest -q tests/test_case_lifecycle.py tests/test_listing_actions.py tests/test_publication_reconciliation.py tests/test_product_dossier.py
29 passed in 0.11s
```

## Revisão de autorização, evidência e idempotência

- Não houve acesso a Amazon, Supabase, Ads, credenciais ou executor externo;
  cada retorno marca `external_mutation=not_executed`.
- Todos os objetos carregam contexto completo; repetição de chave/caso aberto
  retorna o caso existente sem criar tarefa ou evento novo.
- Confirmação exige referências de evidência; estado `executing` passa por
  `verification`, e atualização obsoleta retorna `concurrent_update`.
- O módulo é contrato puro. A integração raiz deve persistir casos/tarefas/
  eventos na mesma transação, aplicar autorização de servidor e reconciliar
  versões durante concorrência.
