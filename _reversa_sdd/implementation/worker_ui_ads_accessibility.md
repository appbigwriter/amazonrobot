# UI Ads exposure — acessibilidade e estados

## Entrega

- A rota de crescimento mantém a prévia Ads somente leitura e agora anuncia o estado usando uma função compartilhada, distinguindo `known/current` (Atual), `estimated` (Estimativa), `exposure_unknown` e dados `stale` (Desatualizada), sem converter indisponibilidade em saúde.
- Depois de uma consulta bem-sucedida, o resultado recebe foco programático para teclado/leitor de tela; em erro ou forbidden o container da mensagem recebe foco, preservando contexto da falha.
- O resultado tem nome acessível (`aria-labelledby`) e `tabIndex=-1`; o botão continua bloqueado durante carregamento.

## Evidências

- `npm test -- --run`: 48 testes aprovados em 2 arquivos.
- `npm run build`: TypeScript e Vite concluídos com sucesso.
- Teste de domínio cobre estados desconhecido, estimado e stale.

## Limites

- A validação de navegador/screenshot permanece pendente neste ambiente; não há chamada adicional à Amazon nem credenciais no cliente.
- A fonte, frescor e bloqueios seguem server-authoritative no endpoint de exposição; a UI apenas os apresenta.
