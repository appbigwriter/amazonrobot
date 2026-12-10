# Deploy do Team Amazon no Easypanel

Este serviço é separado do projeto Supabase. As variáveis do Team Amazon não devem ser adicionadas aos containers `kong`, `rest`, `studio` ou `supabase-gestaodb`.

## Compose recomendado

No Easypanel, o arquivo padrão [`docker-compose.yml`](../docker-compose.yml) já está na raiz do repositório para painéis que procuram exatamente esse nome. Ele é equivalente à variante explícita [`compose.easypanel.yml`](../compose.easypanel.yml). Se a tela permitir informar o nome do arquivo, use `docker-compose.yml`; se oferecer seleção customizada, use `compose.easypanel.yml`. Nenhum deles depende de um `.env` no checkout: todas as variáveis vêm da aba **Environment / Env Variables**. Para execução local com arquivo `.env`, use [`compose.team-amazon.yml`](../compose.team-amazon.yml).

Para verificar uma cópia local do ambiente antes de subir o serviço, execute `PYTHONPATH=src python -m team_amazon.preflight`; o comando carrega `.env` apenas quando as variáveis ainda não existem no processo, nunca imprime valores e mantém a política de escrita externa desativada por padrão. A variante `compose.team-amazon.yml` lê o `.env` local com `format: raw`, preservando valores que contenham `$`.

O Compose de Easypanel cria dois serviços:

- `team-amazon-api`: API e dashboard na porta interna `8000` (sem publicar uma porta fixa no host);
- `team-amazon-worker`: processamento persistente de jobs e sincronizações opt-in, com healthcheck baseado no heartbeat atualizado pelo loop do worker.

Se o Easypanel representar API e worker como serviços separados, replique as mesmas variáveis nos dois serviços.

## Configuração no painel

1. Crie ou abra o projeto do **Team Amazon** no Easypanel.
2. Adicione o repositório `https://github.com/appbigwriter/amazonrobot.git`.
3. Selecione implantação por Docker Compose. Deixe `docker-compose.yml` quando o painel exigir o nome padrão; use `compose.easypanel.yml` somente quando houver um campo de arquivo customizado.
4. Na aba **Environment / Env Variables**, cadastre as variáveis do ambiente. Não cole segredos no YAML nem no repositório.
5. Configure no mínimo `DATABASE_URL`, `CONTROL_TOWER_SCHEMA_NAME=custom_amazonrobot`, `CONTROL_TOWER_PROJECT_ID`, credenciais SP-API/LWA, seller, marketplace e tokens `AUTHORITY_*`.
6. Para liberar Listings Write de forma controlada, adicione também:

   ```env
   AMAZON_SP_API_WRITE_ENABLED=true
   AMAZON_SP_API_AWS_ACCESS_KEY=...
   AMAZON_SP_API_AWS_SECRET_KEY=...
   AMAZON_SP_API_AWS_SESSION_TOKEN=...
   ```

   O token de sessão só é necessário para credenciais temporárias.
7. Clique em **Deploy/Rebuild**. A API deve ficar saudável em `/api/health`; o worker deve permanecer em execução contínua e aparecer como saudável pelo healthcheck do Compose.

No serviço `team-amazon-api`, configure o domínio/roteamento do Easypanel para a porta interna `8000`. Não adicione um binding de host como `8000:8000`, pois o host pode já estar sendo usado por outro serviço.

## Verificação pós-deploy

```text
GET /api/health
GET /api/integrations/capabilities
GET /api/ops/posture
GET /api/ops/preflight
```

Na matriz de capacidades, Listings Write só pode aparecer como `controlled` quando política, credenciais, seller/marketplace e assinatura AWS estiverem presentes. Mesmo assim, cada envio exige permissão `execute`, `execute_external=true`, aprovação e reconciliação.

Se o Easypanel mostrar apenas `supabase-gestaodb`, o Team Amazon ainda não foi implantado nesse servidor; editar o `.env` do Supabase não altera a API do Team Amazon.
