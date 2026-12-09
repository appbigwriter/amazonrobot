# Worker UI — sincronização e retries

## Escopo

Fechamento frontend dos contratos de sincronização Amazon e das tentativas repetíveis de cadastro, diagnóstico e conversa. Nenhuma credencial Amazon/OpenAI foi adicionada ao bundle e nenhum endpoint backend foi alterado.

## Implementado

- Produtos Amazon usam uma ação por página, exibem registros processados e distinguem `partial`, `completed`, `failed` e `not_started`.
- A continuação usa o checkpoint do servidor; não há loop automático nem cursor exposto. O operador pode reiniciar explicitamente do início.
- A tela sincroniza seu estado local quando contexto ou status remoto muda.
- Cadastro de produto gera UUID somente para o conjunto atual de campos, mantém a mesma chave durante erro/retry e a descarta após sucesso. Há guarda de carregamento.
- Diagnóstico mantém `command_id` estável durante retry da mesma intenção e o cliente aceita `requestId` explícito.
- Conversa mantém UUID por contexto + pergunta pendente, sem pré-marcar intenções antes da resposta; uma falha pode ser reenviada e uma pergunta bem-sucedida cria nova intenção se repetida depois.
- Erros FastAPI/Pydantic 422 são apresentados com mensagem e localização legíveis, sem `[object Object]`.
- Status de integração é apresentado como configuração/estado reportado, não como confirmação de saúde; OpenAI mostra “Configurado” e a confirmação ocorre ao usar o assistente.
- Importação de página descarta resposta tardia após troca de contexto/status, evitando progresso de uma conta em outra.
- Cadastro de produto invalida a intenção visual ao trocar contexto e não limpa formulário nem atualiza a lista de outra conta quando a resposta chega tarde.
- Diagnóstico e conversa limpam resultado pendente ao trocar contexto e descartam respostas tardias, mantendo perguntas/análises no escopo original.
- Produtos e seleção de dossiê não são renderizados com dados antigos quando a sessão fica offline.
- Sincronização Amazon oculta progresso/mensagens server-side sem conexão e move foco ao aviso offline.
- Ações de importação e reinício não são renderizadas no estado offline, evitando rótulos de progresso sem autoridade ativa.
- O estado vazio do catálogo recebe foco quando a conexão cai, mantendo a recuperação por teclado consistente.
- A sincronização invalida o escopo pela chave completa de operação/conta/marketplace, evitando reaproveitar checkpoint local quando operações compartilham o mesmo identificador.

## Evidências

Comandos executados em `app/web`:

```text
npm test -- --run
Test Files  2 passed (2)
Tests       69 passed (69)

npm run build
tsc -b && vite build
✓ built
```

Testes adicionados cobrem `idempotency_key`, `restart`/`has_more` e mensagens de validação 422. O smoke browser permanece pendente por indisponibilidade do ambiente CUA; a integração real depende dos endpoints server-side e das permissões retornadas pela sessão.
