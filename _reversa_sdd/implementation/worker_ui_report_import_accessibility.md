# UI importação de relatórios — prévia e foco

## Entrega

- A prévia validada recebe foco e é anunciada como região viva; mensagens de validação, duplicata, erro e importação recebem foco recuperável.
- Alteração do conteúdo continua limpando prévia, checksum e resultado, impedindo importar conteúdo diferente do que foi validado.
- O botão de importação permanece bloqueado sem checksum da prévia atual; duplicatas são exibidas honestamente sem contar novas linhas.
- Trocar contexto limpa conteúdo/prévia/resultado, e validações ou importações antigas são descartadas antes de atualizar a tela.
- A limpeza usa a chave completa do contexto; ao ficar offline, formulário, checksum e resultado deixam de parecer atuais e o estado vazio recebe foco.
- Falhas de leitura, limite, validação e importação usam `role="alert"`/`aria-live="assertive"`; confirmações de prévia/duplicata continuam `status`/`polite`.
- Edição/seleção de arquivo invalida validações e callbacks de `FileReader` anteriores, evitando aplicar conteúdo ou mensagens de outro snapshot.
- Mesmo um arquivo acima do limite ou a limpeza do seletor invalida imediatamente o leitor anterior antes de retornar.

## Evidências

- `npm test -- --run`: 69 testes aprovados em 2 arquivos; `npm run build`: TypeScript e Vite concluídos com sucesso.

## Limites

- Smoke test de navegador permanece pendente neste ambiente.
