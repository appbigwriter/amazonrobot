# UI importação de relatórios — prévia e foco

## Entrega

- A prévia validada recebe foco e é anunciada como região viva; mensagens de validação, duplicata, erro e importação recebem foco recuperável.
- Alteração do conteúdo continua limpando prévia, checksum e resultado, impedindo importar conteúdo diferente do que foi validado.
- O botão de importação permanece bloqueado sem checksum da prévia atual; duplicatas são exibidas honestamente sem contar novas linhas.
- Trocar contexto limpa conteúdo/prévia/resultado, e validações ou importações antigas são descartadas antes de atualizar a tela.

## Evidências

- `npm test -- --run` e `npm run build` executados após a alteração.

## Limites

- Smoke test de navegador permanece pendente neste ambiente.
