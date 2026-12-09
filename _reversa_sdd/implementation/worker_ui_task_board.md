# Worker UI · quadro de tarefas conectado

**Data:** 8 de dezembro de 2026  
**Status:** fluxo conectado aos contratos de transição e verificação do servidor.

## Entregue

- A página Equipe usa `TaskBoard` com tarefas persistidas, responsável, critério,
  caso, status e versão.
- Operador/admin pode iniciar, bloquear, aguardar informação ou retomar uma
  tarefa. Cada mutação envia `expected_version`; conflitos 409 pedem atualização.
- Concluir só habilita após evidência ativa de `manual:verification` com resultado
  `passed` para o mesmo caso. Dependências continuam validadas pelo servidor.
- Reviewer/admin pode registrar parecer humano com resultado, nota mínima de 10
  caracteres e referências ativas; o texto explica que não há mudança na Amazon.
- `ApiTask.version` e metadados de evidência (`caseId`, `verificationResult`) são
  normalizados, inclusive quando o dashboard entrega metadata no excerpt.
- Após mutações a lista é recarregada; modo read-only não habilita ações.

## Evidência

- `npm run build`: sucesso.
- `npm test -- --run`: 2 arquivos / 15 testes passando.
- Teste API cobre transição por versão/evidências e verificação humana.

## Pendências

- Smoke browser não executado por indisponibilidade de navegador controlável.
- Aceite integrado depende da persistência e autoridade reais; nenhum backend foi
  alterado por este worker.
