# Worker UI — permissões efetivas e consumo atribuído

## Escopo

US-19-03 (SPEC-19): consultar consumo e permissões efetivas no contexto autorizado.

## Implementado

- `ApiClient.usage` consulta `GET /api/usage` com operação, conta, marketplace, filtros e limite.
- `UsagePanel` foi integrado à rota Equipe e mostra unidades, custo total, domínio, escopo retornado, itens sem custo e tabela por tarefa/agente.
- O resumo preserva `ads_excluded` e marca explicitamente custo ausente como “Indisponível”; ausência de medição nunca vira custo zero.
- 403 aparece como sem permissão; falha de atualização preserva dados anteriores como stale e oferece retry.
- A tela é somente leitura; `external_mutation` do servidor é exibido e nenhuma gravação de uso é criada no navegador.
- A consulta é invalidada pelo contexto completo (operação, conta e marketplace), filtros são limpos ao trocar de escopo e respostas antigas não substituem a leitura atual; a perda de conexão move o foco ao estado offline.

## Evidências

```text
npm test -- --run
Test Files  2 passed (69 tests passed)

npm run build
tsc -b && vite build
✓ built
```

O teste do cliente cobre filtros contextuais, resumo com custo desconhecido, itens sem custo e separação de Ads.

## Limites

Não houve smoke test de navegador real. Administração de papéis/elevação e gravação de uso continuam sob endpoints de servidor; esta tela não presume competência além da sessão autorizada.
