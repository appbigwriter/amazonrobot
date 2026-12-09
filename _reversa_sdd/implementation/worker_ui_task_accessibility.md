# UI equipe e tarefas — estados e foco

## Entrega

- Estados de tarefa são rotulados como pendente, andamento, bloqueada, aguardando informação, concluída ou desconhecido; não há sucesso implícito para código não reconhecido.
- Mensagens de transição, conflito 409 e parecer humano recebem foco recuperável para teclado/leitor de tela.
- A conclusão continua bloqueada sem evidência de verificação humana aprovada do mesmo caso; o servidor continua autoridade da versão e permissões.
- Evidências selecionadas, caso e parecer são limpos ao trocar o escopo contextual; o estado offline recebe foco e nenhuma fonte de outro contexto pode habilitar conclusão.
- Transições e pareceres em voo são invalidados ao trocar escopo/conexão; respostas tardias não exibem sucesso nem acionam recarga no contexto errado.

## Evidências

- Teste de domínio cobre tarefa bloqueada e desconhecida.
- `npm test -- --run` e `npm run build` executados após a alteração.

## Limites

- Smoke test de navegador permanece pendente neste ambiente.
