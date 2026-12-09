# Worker UI — comparação e exportação de histórico

## Escopo

Extensão do histórico persistido de relatórios em `/relatorios`. A UI compara metadados de dois arquivos retornados por `GET /api/reports/history` e exporta um CSV desses metadados; não reconstrói nem inventa o conteúdo bruto do arquivo.

## Implementado

- Seleção explícita de dois relatórios para comparação.
- Comparação de delta de linhas, cobertura, período, checksum e avisos adicionados.
- Exportação CSV com `evidence_id`, nome, checksum, período, linhas, cobertura, avisos e coleta.
- Mensagem explícita sobre limites: exportação não contém credenciais nem recria dados brutos.
- Estado vazio, loading, erro/retry e ausência de conexão preservados.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       29 passed (29)

npm run build
tsc -b && vite build
✓ built
```

## Limites

Não há endpoint de relatório operacional agregado nem smoke browser para validar o download nativo. A exportação é deliberadamente limitada aos metadados persistidos já autorizados.
