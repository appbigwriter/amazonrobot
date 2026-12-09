# Worker UI — anexos controlados de propostas

## Escopo

Vínculo de evidências já persistidas ao comparador de proposta, sem upload ou criação de fonte no cliente.

## Implementado

- `ApiClient` lista `GET /api/proposals/{id}/attachments` e anexa via `POST /api/proposals/{id}/attachments`, sempre com contexto e revisão explícitos.
- O comparador carrega os vínculos server-authoritative ao abrir a revisão e preserva IDs sem conteúdo como indisponíveis.
- Reviewer/admin/operador só pode anexar fontes `available` já retornadas pelo contexto; IDs proibidos, inativos ou fora do escopo são rejeitados pelo servidor.
- Seleção, loading, erro/403, sucesso e ausência de fontes são visíveis; nenhum arquivo local é enviado e nenhuma mutação Amazon ocorre.
- A ação de anexar usa o mesmo comparador e atualiza os vínculos após confirmação do servidor.
- Carregamento e anexação descartam respostas antigas quando a revisão muda enquanto o modal permanece aberto.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       36 passed (36)

npm run build
tsc -b && vite build
✓ built
```

## Limites

Smoke browser não executado. O backend continua sendo a autoridade para escopo, atividade e permissão das evidências.
