# Worker UI — requisitos de categoria para listing

## Escopo

Melhoria do painel de requisitos em `/listings` usando `GET /api/products/{id}/requirements`.

## Implementado

- Troca de contexto e produto limpa imediatamente os requisitos anteriores para evitar mistura entre produtos.
- Estados loading, erro com retry, vazio, indisponível e forbidden explícitos.
- Status `requirements_available` exibe tipo, schema, escopo, timestamp, evidência, campos obrigatórios, faltantes e avisos.
- Status desconhecido/forbidden não inventa campos nem trata ausência como validação concluída.
- Disclosure preservado: consulta cobre apenas campos obrigatórios de nível principal; não valida schema completo nem publica listing.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       33 passed (33)

npm run build
tsc -b && vite build
✓ built
```

## Limites

Submissão/publicação de versão e smoke browser continuam fora do escopo.
