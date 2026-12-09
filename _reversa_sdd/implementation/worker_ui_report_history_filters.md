# Worker UI — histórico de relatórios e filtros

## Escopo

Fatia de UI para localizar relatórios persistidos no contexto autorizado sem consultar ou recriar conteúdo bruto:

- filtro local por cobertura `complete`, `partial` ou `unknown`;
- busca por nome, identificador de evidência, checksum, período e avisos;
- contador de itens exibidos versus itens retornados pelo servidor;
- comparação de metadados restrita aos itens atualmente visíveis;
- exportação CSV limitada aos metadados atualmente exibidos.
- filtros locais são limpos ao trocar o contexto autorizado, evitando ocultação silenciosa de relatórios da nova conta/marketplace.
- Respostas assíncronas antigas do histórico são descartadas após troca de contexto para preservar autoridade da leitura atual.

Itens sem cobertura reconhecida permanecem explicitamente como desconhecidos. Alterar um filtro limpa a seleção de comparação para evitar comparar um item oculto.

## Evidências

- `npm test -- --run`: 65 testes aprovados em 2 arquivos.
- `npm run build`: TypeScript e Vite concluídos; 48 módulos transformados.
- Teste unitário cobre cobertura desconhecida, busca case-insensitive e avisos.

## Limites

- Os filtros são sobre a página de histórico já retornada pela API; não há paginação nova inventada no cliente.
- Nenhuma publicação, mutação Amazon ou integração externa foi adicionada.
- Smoke test de navegador continua pendente no ambiente desta worker.
