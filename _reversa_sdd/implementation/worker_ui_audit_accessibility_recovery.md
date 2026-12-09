# Worker UI — timeline de auditoria acessível e recuperação

## Escopo

Fatia de recuperação/acessibilidade de SPEC-09, relacionada ao painel de auditoria usado na configuração e na investigação de incidentes (US-09-04). Não existe endpoint de incidente/suporte no contrato atual; a UI não inventa um fluxo de envio externo.

## Implementado

- A timeline preserva eventos já lidos como `stale` quando uma atualização falha e oferece retry explícito.
- Respostas 403 são exibidas como `forbidden`; ausência de dados permanece `empty`; cobertura `unknown` não é apresentada como completa.
- O detalhe de evento tem diálogo nomeado, foco ao abrir, retorno ao botão de origem e fechamento por Escape/Fechar.
- Filtros possuem labels associados e ações continuam server-authoritative, usando cursor opaco e contexto ativo.
- A timeline nunca transforma auditoria parcial em autorização, sucesso externo ou incidente resolvido.
- Ao perder conexão, eventos, filtros e detalhes são ocultados pelo estado offline e o aviso recebe foco programático; nenhuma leitura anterior parece atual.
- Atualizações e filtros invalidam requisições por contexto completo (operação, conta e marketplace); após refresh bem-sucedido com foco solicitado, a lista recebe foco para continuidade por teclado.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       69 passed (69)

npm run build
tsc -b && vite build
✓ built
```

Teste unitário cobre a distinção entre cobertura completa, parcial e desconhecida.

## Limites

Aceitação com leitor de tela/navegador real ainda depende de smoke test manual. Qualificação de incidente, runbook, restauração, secret manager e suporte externo permanecem pendentes de contratos/operação; nenhum canal externo é acionado pela UI.
