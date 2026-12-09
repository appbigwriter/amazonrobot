# UI configurações — recuperação de foco e estados das integrações

## Entrega

- O painel de configurações agora recupera foco no resultado após uma atualização server-authoritative e no container de erro, stale ou forbidden quando a consulta falha.
- O resumo das integrações é anunciado como região viva e permanece navegável por teclado sem mover foco durante a abertura inicial.
- Estados de sincronização desconhecidos são apresentados como “Estado de sincronização desconhecido”; a configuração permanece distinta de disponibilidade e não expõe credenciais.

## Evidências

- Teste de domínio cobre sincronização desconhecida, modo somente leitura e configuração ausente.
- `npm test -- --run`: 50 testes aprovados em 2 arquivos.
- `npm run build`: TypeScript e Vite concluídos com sucesso.

## Limites

- Smoke test de navegador permanece pendente neste ambiente.
