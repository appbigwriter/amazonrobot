# Worker UI — estado de integrações em Configurações

## Escopo

US-22-01/02 (SPEC-22): consultar fontes e escopos autorizados sem expor credenciais ou presumir saúde externa.

## Implementado

- A rota Configurações possui painel dedicado conectado a `GET /api/integrations/status`.
- Refresh é explícito e mantém a última resposta como `stale` quando a atualização falha.
- Estados `offline/empty`, `loading`, `403 forbidden` e erro inicial têm mensagens distintas e retry.
- Amazon mostra configuração declarada, modo leitura, sincronização, itens processados, `has_more`, última importação e código sanitizado de erro.
- Assistente e banco são exibidos como configuração/conexão informada, sem chamar isso de saúde validada e sem exibir segredos.
- Escopos/contas continuam somente leitura e ações permanecem sujeitas à revalidação server-side.

## Evidências

```text
npm test -- --run
Test Files  2 passed (47 tests passed)

npm run build
tsc -b && vite build
✓ built
```

## Limites

Administração de usuários/roles, revogação e validação live de credenciais continuam dependentes de endpoints/operação; não há smoke test de navegador nesta sessão.
