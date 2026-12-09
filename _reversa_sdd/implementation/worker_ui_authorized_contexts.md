# Worker UI — escopos e contextos autorizados

## Escopo

US-22-02: tornar visíveis os escopos retornados pela sessão sem inventar administração de usuários.

## Implementado

- Configurações exibe todos os contextos retornados pela sessão, com conta, marketplace, identificadores opacos, permissão, moeda e fuso.
- O contexto ativo é destacado; a tabela é somente leitura e não promete alteração de escopos localmente.
- Offline, sessão sem contextos e estado conectado são diferenciados; toda ação continua sujeita à revalidação server-authoritative.
- Ao perder a conexão, o estado offline recebe foco programático e não deixa a tabela de escopos parecer atual.
- Permissões fora do contrato conhecido aparecem como `Permissão desconhecida`, sem exibir códigos crus como se fossem capacidades válidas.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       68 passed (68)

npm run build
tsc -b && vite build
✓ built
```

## Limites

Não existe endpoint real de administração de usuários/escopos no contrato atual; nenhuma mutação administrativa foi inventada. Smoke browser permanece pendente.
