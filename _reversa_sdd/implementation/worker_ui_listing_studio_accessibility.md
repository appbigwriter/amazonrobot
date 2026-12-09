# Worker UI — Studio de listings contextual

## Implementado

- Troca de operação/conta/marketplace limpa produto selecionado, rascunho e mensagens do Studio.
- Respostas tardias de geração são descartadas quando o produto ou contexto muda.
- Offline oculta o formulário e o rascunho, informa que a chave de acesso é necessária e move foco ao estado vazio.
- O Studio continua somente rascunho revisável; nenhum publish ou mutação Amazon foi adicionado.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       69 passed (69)

npm run build
tsc -b && vite build
✓ built
```

## Limites

Smoke browser permanece pendente; publicação continua indisponível por contrato.
