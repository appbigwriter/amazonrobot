# Worker UI · requisitos de categoria no Studio

**Data:** 8 de dezembro de 2026  
**Status:** consulta read-only conectada ao contrato do servidor.

## Entregue

- Studio agora oferece consulta de requisitos por produto em
  `GET /api/products/{id}/requirements` com contexto na query.
- Renderiza tipo de produto, campos obrigatórios, faltantes, versão do schema,
  evidência, horário, escopo de validação e avisos retornados.
- Explicita que o resultado cobre apenas campos obrigatórios de nível principal;
  não é validação completa nem publicação.
- Estados de conexão, loading, erro/retry e acesso negado permanecem honestos;
  nenhuma categoria ou campo é inventado quando a fonte não responde.
- Cards de integração agora usam “Configurado”/“Somente leitura” sem sugerir
  saúde validada; Assistente informa que a confirmação ocorre ao usá-lo.

## Evidência

- `npm run build`: sucesso.
- `npm test -- --run`: 2 arquivos / 16 testes passando.
- Teste verifica query contextual e normalização do contrato de requisitos.

## Pendências

- Smoke browser não executado por indisponibilidade de navegador controlável.
- Aceite externo depende da fonte Amazon autorizada e do servidor em execução.
