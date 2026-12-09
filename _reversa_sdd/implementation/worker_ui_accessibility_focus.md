# Worker UI — acessibilidade e recuperação de foco

## Escopo

US-09-04: recuperação de foco no comparador modal de propostas.

## Implementado

- O modal captura `Tab` e `Shift+Tab` entre controles habilitados, retornando do primeiro ao último e vice-versa.
- Controles desabilitados durante loading não entram no ciclo de foco.
- O foco inicial continua indo para o diálogo e o foco de origem é restaurado ao fechar/desmontar.
- A regra de ciclo foi extraída para `focusLoopIndex` e coberta por teste unitário.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       37 passed (37)

npm run build
tsc -b && vite build
✓ built
```

## Limites

Aceitação browser completa (leitor de tela, rota inteira e foco em todos os painéis) ainda requer execução manual.
