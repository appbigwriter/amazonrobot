# Worker UI — conexão e foco

## Escopo

O popover de conexão agora:

- move o foco para a chave de acesso ao abrir quando a sessão está desconectada;
- move o foco para o diálogo em modo conectado/demonstração;
- fecha com `Escape` e devolve o foco ao botão que abriu;
- identifica o diálogo por `aria-controls`/`aria-label`;
- coloca mensagens de falha em foco com `role="alert"`.

A chave continua sendo enviada somente pela sessão corrente e não é persistida pela UI.

## Evidências

- `npm test -- --run`: 66 testes aprovados em 2 arquivos.
- `npm run build`: TypeScript e Vite concluídos; 49 módulos transformados.

## Limites

- Teste automatizado de interação com navegador/leitor de tela permanece pendente neste ambiente.
- O servidor continua sendo a autoridade para autenticação e autorização.
