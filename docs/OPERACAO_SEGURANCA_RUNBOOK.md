# Runbook de Operação, Segurança, Retenção e Backup/Restore (`GAP-12` / `SPEC-10`)

## 1. Gestão de Segredos e Cofre em Produção
- Desenvolvimento local utiliza `.env` (ignorado no Git) e `AUTHORITY_*_TOKEN` ou concessões dinâmicas persistidas em `custom_amazonrobot.access_grants` (sempre armazenando apenas hash SHA-256).
- **Migração para produção:**
  1. Provisionar `DATABASE_URL`, credenciais LWA/SP-API (`AMAZON_SP_API_*`), OpenAI (`OPENAI_API_KEY`) e tokens administrativos em cofre gerenciado (AWS Secrets Manager / Azure Key Vault / Vault).
  2. Definir `TEAM_AMAZON_SECRET_PROVIDER=vault` (ou `aws_secrets_manager`) e `TEAM_AMAZON_TLS_TERMINATION=reverse_proxy_tls` no ambiente do serviço.
  3. Confirmar via `GET /api/ops/posture` ou painel **Configurações → Operação, incidentes, backup/restore e retenção** que `pending_infra_items` está vazio.
  4. Nunca logar segredos em stdout; manter `Redactor` ativo nas trilhas de auditoria e exportações.
- Quando `TEAM_AMAZON_SECRET_PROVIDER` não for `env`, o `SecretVaultProvider` resolve as credenciais SP-API em memória e as injeta somente nos conectores e no pré-flight; a matriz de capacidades deve refletir o estado do cofre sem expor valores.
- O hook aceita o contrato simples `{ "value": "..." }` e o formato comum do Vault KV v2 (`data.data.<chave>`); respostas inválidas ou indisponíveis permanecem bloqueadas (fail-closed).
- A mesma resolução é usada para `OPENAI_API_KEY`/`OPENAI_MODEL` nos fluxos de conversa, geração de listing e jobs de agentes; não é necessário expor a chave do LLM diretamente no processo quando o cofre estiver configurado.

## 2. Política de Retenção e Descarte (`AB-14` / `US-04-04`)
- **`audit_events`:** imutáveis e preservados integralmente (nunca removidos pelo expurgo).
- **`evidences` ativas e em quarentena:** preservadas; itens `quarantined` têm download bloqueado (`HTTP 403 evidence_quarantined`).
- **`export_jobs` expirados:** removidos periodicamente via `POST /api/ops/retention/sweep` (primeiro `dry_run: true`, depois `dry_run: false`).

## 2.1 Desbloqueio controlado do Listings Write (`GAP-14`)
- O padrão é bloqueado. Para habilitar a capacidade, provisionar no cofre as chaves de assinatura AWS usadas pelo SP-API (`AMAZON_SP_API_AWS_ACCESS_KEY`, `AMAZON_SP_API_AWS_SECRET_KEY` e, quando aplicável, `AMAZON_SP_API_AWS_SESSION_TOKEN`) e definir `AMAZON_SP_API_WRITE_ENABLED=true`.
- Confirmar `seller_id`, marketplace e credenciais LWA válidos no mesmo contexto. O endpoint `GET /api/integrations/capabilities` deve retornar `amazon:listings-write.write_mode=controlled`.
- O mesmo endpoint expõe `blockers`/`write_blockers` sem revelar valores secretos. Os códigos esperados são `sp_api_write_disabled_by_policy`, `sp_api_credentials_missing`, `sp_api_context_mismatch` e `aws_sigv4_keys_missing`; resolver todos antes de solicitar a aprovação.
- Cada envio ainda exige permissão `execute`, `execute_external=true`, SKU, payload `productType/patches` e `authorized_reference` de aprovação. O sistema grava o envio como `awaiting_confirmation`; concluir com leitura SP-API e `POST /api/publications/{attempt_id}/reconcile`.

## 2.2 Ledger de custo do LLM

O uso de tokens não é tratado como preço. Para permitir uma estimativa auditável nos jobs de agentes, configure no API e no worker:

```env
TEAM_AMAZON_LLM_INPUT_USD_PER_1K=<tarifa de entrada>
TEAM_AMAZON_LLM_OUTPUT_USD_PER_1K=<tarifa de saída>
```

As duas tarifas são obrigatórias para marcar o custo como `estimated`; sem elas, o ledger permanece `unknown` e não declara custo zero.
- Nunca habilitar essa flag em desenvolvimento sem sandbox, aprovação humana e plano de reconciliação. Ausência de qualquer requisito aparece como `policy_disabled`, `credentials_missing` ou bloqueio de autorização na matriz.

## 2.3 Worker assíncrono e recuperação de jobs
- Execute `team_amazon.worker` como serviço dedicado (o serviço `team-amazon-worker` do compose já usa modo contínuo); a API apenas enfileira jobs persistidos.
- O worker grava um heartbeat em `TEAM_AMAZON_WORKER_HEARTBEAT_PATH` (padrão `/tmp/team-amazon-worker.heartbeat`); o healthcheck do Compose usa `python -m team_amazon.worker --healthcheck` e considera obsoleto um marcador mais antigo que `TEAM_AMAZON_WORKER_HEARTBEAT_MAX_AGE_SECONDS` (padrão 120s).
- O claim usa `FOR UPDATE SKIP LOCKED`, impedindo execução duplicada em múltiplos workers.
- Se um processo morrer com um job em `running`, ele pode ser retomado após `TEAM_AMAZON_WORKER_STALE_SECONDS` (padrão 900 segundos, mínimo 30). Ajuste somente após observar a duração máxima real dos jobs.
- Exceções de um especialista são registradas como `failed` e não interrompem o consumo dos demais jobs; investigar o erro e reenfileirar conscientemente, respeitando idempotência.
- A sincronização de campanhas Amazon Ads é somente leitura e opt-in: defina `AMAZON_ADS_SYNC_ENABLED=true` e, se necessário, `TEAM_AMAZON_ADS_SYNC_INTERVAL_SECONDS` (mínimo 60s). Cada execução grava evidência e snapshot contextual; nenhuma campanha ou verba é alterada pelo worker.
- A sincronização Catalog/Pricing é somente leitura e opt-in: defina `AMAZON_SP_API_CATALOG_PRICING_ENABLED=true` e, se necessário, `TEAM_AMAZON_CATALOG_PRICING_SYNC_INTERVAL_SECONDS`/`TEAM_AMAZON_CATALOG_PRICING_MAX_ITEMS`. Cada ASIN observado grava evidência e snapshot contextual; o endpoint manual é `POST /api/catalog-pricing/sync`.

## 2.4 Mutação controlada de orçamento Amazon Ads
- A escrita de orçamento permanece bloqueada por padrão. Para habilitá-la, configure `AMAZON_ADS_WRITE_ENABLED=true` no cofre, além das quatro credenciais Ads (`AMAZON_ADS_CLIENT_ID`, `AMAZON_ADS_CLIENT_SECRET`, `AMAZON_ADS_REFRESH_TOKEN` e `AMAZON_ADS_PROFILE_ID`).
- A chamada operacional usa `POST /api/ads/campaigns/budget`, exige permissão `execute`, `authorization_ref`, guardrails de limite/reserva e política vigente. Sem `execute_external=true`, o resultado é apenas `eligible_for_review`.
- Com `execute_external=true`, o serviço envia a alteração ao contrato SP v3 (`PUT /sp/campaigns`), registra `awaiting_confirmation` e exige nova leitura/reconciliação antes de considerar o orçamento confirmado. Falha, timeout ou resposta ambígua nunca é interpretada como sucesso.

## 3. Protocolo de Backup e Restore (`US-10-04`)
1. **Gerar backup isolado do schema `custom_amazonrobot`:**
   ```powershell
   .\scripts\ops_backup_restore.ps1 -Action backup -OutputDir .\backups
   ```
2. **Validar integridade do dump antes de qualquer janela:**
   ```powershell
   .\scripts\ops_backup_restore.ps1 -Action verify-dump -DumpFile .\backups\custom_amazonrobot_<timestamp>.dump
   ```
3. **Bloqueio obrigatório para ações externas incertas:** se houver execuções/publicações/reservas em status `unknown` ou `sent_assisted`, usar `-ExternalActionsUnknown` e **não** restaurar antes de reconciliar o estado externo.
4. **Restaurar em homologação isolada e validar migrações/saúde:**
   ```powershell
   .\scripts\ops_backup_restore.ps1 -Action restore -DumpFile .\backups\custom_amazonrobot_<timestamp>.dump
   python -m team_amazon.persistence health
   ```
5. **Registrar o Restore Release Gate** na UI (`/configuracoes`) ou via `POST /api/ops/restore-gate` para liberar retorno operacional com trilha auditável.

### Ensaio isolado automatizado

Para validar as migrations e o ciclo `pg_dump`/`pg_restore` sem tocar no Supabase de produção:

```powershell
pwsh -NoProfile -NonInteractive -File .\scripts\ops_backup_restore_docker.ps1 -ApplyProjectMigrations
```

O comando cria um PostgreSQL efêmero, aplica as migrations de `custom_amazonrobot`, restaura em um segundo banco, verifica um registro e remove o container. O resultado inclui `elapsed_seconds` e `external_actions_replayed=false`. O mesmo gate é executado automaticamente pelo workflow `Team Amazon isolated restore gate`.

Esse ensaio não substitui a janela de homologação: para liberar piloto, anexe um dump real com dossiês/histórico, registre RPO/RTO observado e avalie o gate com `external_state_known=true`.
