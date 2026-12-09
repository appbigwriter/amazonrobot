# Worker UI — acessibilidade e recuperação de decisão

## Escopo

Incremento local nos elementos reutilizáveis SPEC-41, SPEC-42 e SPEC-43. Nenhuma rota backend foi inventada ou alterada; download de evidência continua dependente de autorização server-side.

## Implementado

- Tabela de produtos anuncia a contagem de seleção, expõe `aria-sort` e permite abrir uma linha com Enter ou Espaço.
- Evidência disponível mantém trecho textual focável; fonte indisponível preserva título, revisão e última observação; quarentena continua bloqueada.
- Comparador captura o elemento que abriu o diálogo e devolve o foco ao fechar.
- Aprovação fica bloqueada durante envio e após timeout/falha retryable; o resultado é exibido como desconhecido, sem apresentar aprovação local. O usuário precisa recarregar o estado antes de nova tentativa.
- Erro não retryable continua sendo erro explícito.
- Helpers de domínio `decisionCanSubmit` e `decisionFailureState` têm teste unitário independente.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       20 passed (20)

npm run build
tsc -b && vite build
✓ built
```

## Limites

- O backend atual não expõe endpoint de download autorizado; o botão de evidência permanece solicitação informativa e não cria URL privilegiada.
- Smoke de navegador/leitor de tela permanece pendente por indisponibilidade de CUA.
