# UI configurações — recuperação de foco e estados das integrações

## Entrega

- O painel de configurações agora recupera foco no resultado após uma atualização server-authoritative e no container de erro, stale ou forbidden quando a consulta falha.
- O resumo das integrações é anunciado como região viva e permanece navegável por teclado sem mover foco durante a abertura inicial.
- Estados de sincronização desconhecidos são apresentados como “Estado de sincronização desconhecido”; a configuração permanece distinta de disponibilidade e não expõe credenciais.
- Troca de contexto ou desconexão invalida consultas anteriores e limpa o snapshot; o estado offline recebe foco e não mostra a última integração como se fosse atual.
- A invalidação usa o escopo contextual completo, incluindo conta e marketplace autorizados, antes de aceitar qualquer novo snapshot.

## Evidências

- Teste de domínio cobre sincronização desconhecida, modo somente leitura e configuração ausente.
- `npm test -- --run`: 69 testes aprovados em 2 arquivos.
- `npm run build`: TypeScript e Vite concluídos com sucesso.

## Limites

- Smoke test de navegador permanece pendente neste ambiente.
