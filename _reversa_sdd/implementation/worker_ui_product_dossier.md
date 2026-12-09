# Worker UI — dossiê de produto

## Escopo

Incremento SPEC-14 usando o endpoint existente `GET /api/products/{product_id}`. O frontend não cria atributos, histórico ou plano localmente: apresenta apenas o objeto persistido retornado pelo contexto autorizado.

## Implementado

- `ApiClient.productDetail` envia `operation_id`, `account_id` e `marketplace_id` e normaliza identificadores, versão, estado, moeda, atributos, observações e timestamps.
- A seleção de produto abre uma seção “Dossiê persistido” com loading, vazio/offline, erro/retry e dados JSON seguros para atributos/observações.
- Troca de contexto limpa produto e proposta selecionados antes de consultar o novo contexto.
- Dossiê sem atributos/observações mostra ausência explícita, sem inventar valores.
- Carga inicial e retry usam guarda de requisição para não aplicar resposta de produto/contexto anterior.
- Ao perder conexão, o dossiê e seus estados transitórios deixam de ser renderizados e o aviso offline recebe foco.
- A carga usa a chave contextual completa antes de aceitar o dossiê, evitando reaproveitar a ficha de uma conta ou marketplace anterior.
- Blocos de erro reutilizados pelo dossiê agora recebem foco automaticamente, mantendo retry acessível sem depender de seletor específico.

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

O contrato disponível não fornece histórico, plano ou módulos vinculados; essas partes de US-14-04 permanecem pendentes. Smoke browser permanece pendente por indisponibilidade do CUA.
