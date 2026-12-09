# Worker agents — transições de tarefas e desbloqueio (SPEC-13 / SPEC-25)

## Objetivo

Completar o plano de caso: tarefas com dependência permanecem bloqueadas até o
predecessor terminar com evidência; a mudança libera dependentes e registra o evento.

## Entregas

- `src/team_amazon/case_lifecycle.py`
  - `update_case_task`: máquina de estados, versão otimista, motivo para
    bloqueio/falha/cancelamento e evidência obrigatória ao concluir;
  - dependências pendentes impedem avanço; conclusão libera dependentes para
    `ready` e registra `TaskTransitioned`;
  - casos encerrados não aceitam atualizações.
- `tests/test_case_lifecycle.py`: treze cenários de predecessor, desbloqueio,
  evidência ausente, versão, motivo e terminalidade.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-13-03 Acompanhar plano e bloqueios | implementado para revisão | predecessor concluído com evidência libera próximo passo. |
| US-25-02 Planejar tarefas e dependências | reforçado | DAG ganha transições auditáveis e bloqueio de despacho. |
| US-06-03 Exigir transições/verificação | reforçado | tarefa não conclui sem evidência nem versão atual. |

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
13 passed in 0.09s
```

## Limites e autorização

- Nenhum executor, Amazon, Supabase, credencial ou ação externa foi acessado.
- API raiz deve persistir tarefa/evento transacionalmente, aplicar escopo e
  impedir corrida concorrente no repositório.
- `ready` significa pré-condições locais satisfeitas, não execução nem sucesso comercial.
