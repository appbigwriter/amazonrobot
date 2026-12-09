# Worker UI — exportação de histórico autorizado

## Escopo

US-21-04: exportar apenas metadados do histórico no contexto autorizado.

## Implementado

- Exportação de relatórios é desabilitada offline e só é preparada com sessão/contexto ativo.
- O nome do CSV incorpora conta e marketplace sanitizados, mantendo o escopo visível sem incluir conteúdo bruto.
- Falha de atualização preserva histórico anterior como `stale`, bloqueia interpretação de dados antigos como atuais e oferece retry.
- CSV contém somente metadados persistidos retornados pelo endpoint autorizado: evidência, checksum, período, linhas, cobertura, avisos e coleta.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       41 passed (41)

npm run build
tsc -b && vite build
✓ built
```

## Limites

Download nativo depende do navegador; não há endpoint de exportação bruta de relatórios e nenhum conteúdo bruto é inventado.
