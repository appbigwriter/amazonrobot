# Runbook de Operação, Segurança, Retenção e Backup/Restore (`GAP-12` / `SPEC-10`)

## 1. Gestão de Segredos e Cofre em Produção
- Desenvolvimento local utiliza `.env` (ignorado no Git) e `AUTHORITY_*_TOKEN` ou concessões dinâmicas persistidas em `custom_amazonrobot.access_grants` (sempre armazenando apenas hash SHA-256).
- **Migração para produção:**
  1. Provisionar `DATABASE_URL`, credenciais LWA/SP-API (`AMAZON_SP_API_*`), OpenAI (`OPENAI_API_KEY`) e tokens administrativos em cofre gerenciado (AWS Secrets Manager / Azure Key Vault / Vault).
  2. Definir `TEAM_AMAZON_SECRET_PROVIDER=vault` (ou `aws_secrets_manager`) e `TEAM_AMAZON_TLS_TERMINATION=reverse_proxy_tls` no ambiente do serviço.
  3. Confirmar via `GET /api/ops/posture` ou painel **Configurações → Operação, incidentes, backup/restore e retenção** que `pending_infra_items` está vazio.
  4. Nunca logar segredos em stdout; manter `Redactor` ativo nas trilhas de auditoria e exportações.

## 2. Política de Retenção e Descarte (`AB-14` / `US-04-04`)
- **`audit_events`:** imutáveis e preservados integralmente (nunca removidos pelo expurgo).
- **`evidences` ativas e em quarentena:** preservadas; itens `quarantined` têm download bloqueado (`HTTP 403 evidence_quarantined`).
- **`export_jobs` expirados:** removidos periodicamente via `POST /api/ops/retention/sweep` (primeiro `dry_run: true`, depois `dry_run: false`).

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
