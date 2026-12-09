# Integração real — revisão em andamento

Data: 2026-12-08. Aprovação de sprint depende dos critérios das stories, não do encerramento de um worker.

## Verificações realizadas pelo orquestrador

- Supabase custom schema: API respondeu HTTP 200 com `Accept-Profile: custom_amazonrobot` após correção de variáveis duplicadas no servidor.
- PostgreSQL direto: acesso confirmado, schema existente.
- Amazon OAuth: credenciais locais validadas, sem impressão de tokens.
- Amazon Listings Items: consulta real retornou 15 listings, sem próxima página.
- Status retornados na consulta: 15 `DISCOVERABLE`, 14 `BUYABLE`.
- Uma ocorrência `WARNING`, código `18448`: atributos `item_dimensions` e `recommended_uses_for_product` ausentes. A mensagem da Amazon informa impacto em qualidade e explicita que não bloqueia a exibição.

Os estados acima são um retrato da consulta. Não representam métricas de impressões, sessões, posição, conversão ou prova de causa comercial. O listing sem `BUYABLE` exige inspeção individual antes de concluir o motivo.

## Fluxo em implementação

1. Persistir produtos/casos/tarefas/evidências/propostas no PostgreSQL.
2. Aplicar autenticação e contexto no servidor HTTP.
3. Conectar dashboard sem dados simulados por padrão.
4. Importar listings reais com identidade e deduplicação.
5. Gerar rascunhos editoriais revisáveis e preservar lacunas de dados.
6. Validar persistência após reinício, permissões e mensagens de erro.

## Revisões em correção

- Separar módulos de persistência e serviço HTTP, evitando contratos incompatíveis entre workers.
- Filtrar operação/conta/marketplace explicitamente no SQL; RLS não restringe uma conexão superusuária.
- Não aceitar status do agente como aceite das stories.
- Evitar tokens ou credenciais no frontend, logs, commits e imagens Docker.

Matriz de aceite: [STORY_STATUS.md](STORY_STATUS.md). Até cada critério ser revisado, a story permanece em revisão pendente, mesmo que existam comportamentos locais implementados.
