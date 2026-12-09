# Worker UI — comparação e exportação de histórico

## Escopo

Extensão do histórico persistido de relatórios em `/relatorios`. A UI compara metadados de dois arquivos retornados por `GET /api/reports/history` e exporta um CSV desses metadados; não reconstrói nem inventa o conteúdo bruto do arquivo.

## Implementado

- Seleção explícita de dois relatórios para comparação.
- Comparação de delta de linhas, cobertura, período, checksum e avisos adicionados.
- Exportação CSV com `evidence_id`, nome, checksum, período, linhas, cobertura, avisos e coleta.
- Mensagem explícita sobre limites: exportação não contém credenciais nem recria dados brutos.
- Estado vazio, loading, erro/retry e ausência de conexão preservados.
- Estado de download distingue preparação, sucesso informado ao operador e indisponibilidade do navegador; sucesso não é afirmado antes de preparar o link.
- Falhas da comparação operacional e da exportação autorizada agora usam o alvo de foco recuperável, para que teclado/leitor de tela alcance o erro renderizado.
- Comparação e exportação usam contadores de requisição e renovam a chave de idempotência ao trocar contexto; respostas antigas não chegam ao novo escopo.
- Iniciar uma nova comparação também invalida a chave e o export anterior, evitando reutilizar snapshot de outro resultado no mesmo contexto.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       29 passed (29)

npm run build
tsc -b && vite build
✓ built
```

Validação posterior após o estado de download: `npm test -- --run` passou com 30 testes; `npm run build` passou novamente.

## Limites

Não há endpoint de relatório operacional agregado nem smoke browser para validar o download nativo. A exportação é deliberadamente limitada aos metadados persistidos já autorizados.
