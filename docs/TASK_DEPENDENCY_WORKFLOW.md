# Fluxo de dependências de tarefas

Este fluxo mantém a ordem de execução no contexto autorizado (`operation_id`, `account_id` e `marketplace_id`). Dependências são referências imutáveis a outras tarefas do mesmo caso.

## Criar uma tarefa dependente

Use `POST /api/tasks` com uma lista `depends_on` contendo os IDs das tarefas predecessoras:

```json
{
  "context": {
    "operation_id": "op-1",
    "account_id": "seller-1",
    "marketplace_id": "ATVPDKIKX0DER"
  },
  "case_id": "case-1",
  "title": "Revisar conteúdo",
  "assignee": "catalog-specialist",
  "criterion": "Campos obrigatórios conferidos",
  "depends_on": ["task-coleta"],
  "idempotency_key": "task-revisao-v1"
}
```

O quadro de tarefas exibe o ID estável de cada cartão, a contagem de dependências e a lista detalhada. A visão Kanban mantém a mesma informação por status.

## Regras de integridade

- A predecessora precisa existir no mesmo caso e contexto.
- Dependência desconhecida retorna `409 dependency_not_found`.
- Ciclos retornam `409 dependency_cycle` antes da persistência.
- Uma tarefa só pode ser concluída quando suas dependências estiverem concluídas e a evidência humana exigida estiver selecionada.
- Trocas de status usam `expected_version`; conflito de concorrência retorna `409` e exige atualização do quadro.

## Verificação operacional

1. Consulte `GET /api/tasks` no contexto autorizado.
2. Confirme `depends_on` e `version` da tarefa.
3. No quadro, copie o ID exibido no cartão para compor a próxima tarefa.
4. Após qualquer conflito, use **Atualizar** antes de tentar novamente.

Nenhuma dependência autoriza alteração externa na Amazon; o fluxo apenas governa a ordem e a verificação interna.
