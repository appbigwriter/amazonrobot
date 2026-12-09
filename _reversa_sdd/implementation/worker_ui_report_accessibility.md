# UI histórico de relatórios — foco e estados de comparação

## Entrega

- Atualização manual, falha stale/erro e exportação local recuperam foco para a mensagem relevante; comparação operacional bem-sucedida move foco para o resultado server-authoritative quando presente.
- Classes de status da comparação distinguem resultado suportado, inconclusivo e desconhecido; o histórico não inventa completude.
- Exportações mantêm validação server-authoritative de metadados, checksum e expiração antes do download.
- Histórico e comparação são invalidados pela chave completa do contexto; ao ficar offline, itens e ações deixam de parecer atuais e o estado vazio recebe foco.

## Evidências

- Teste de domínio cobre estados inconclusivo e desconhecido da comparação.
- `npm test -- --run`: 69 testes aprovados em 2 arquivos; `npm run build`: TypeScript e Vite concluídos com sucesso.

## Limites

- Smoke test de navegador permanece pendente neste ambiente.
