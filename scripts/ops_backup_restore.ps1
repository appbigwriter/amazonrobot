<#
.SYNOPSIS
Backup e ensaio de restauração isolado no schema custom_amazonrobot (GAP-12 / US-10-04).
Nunca exibe DATABASE_URL/senhas nem executa mutações externas na Amazon.
#>
param(
    [ValidateSet("backup", "verify-dump", "restore-dry-run", "restore")]
    [string]$Action = "backup",
    [string]$OutputDir = ".\\backups",
    [string]$DumpFile = "",
    [switch]$ExternalActionsUnknown
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if (-not $env:DATABASE_URL) {
    $envPath = Join-Path (Split-Path $PSScriptRoot -Parent) ".env"
    if (Test-Path $envPath) {
        Get-Content $envPath | ForEach-Object {
            if ($_ -match '^DATABASE_URL=(.+)$' -and -not $env:DATABASE_URL) {
                $env:DATABASE_URL = $Matches[1].Trim().Trim('"').Trim("'")
            }
        }
    }
}

if (-not $env:DATABASE_URL) {
    throw "DATABASE_URL ausente; configure a variável de ambiente antes de continuar."
}

if ($Action -in @("restore", "restore-dry-run") -and $ExternalActionsUnknown.IsPresent) {
    throw "RESTORE_BLOCKED: ações externas em estado desconhecido devem ser reconciliadas antes de restaurar."
}

if ($Action -eq "backup") {
    New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null
    $stamp = (Get-Date).ToUniversalTime().ToString("yyyyMMddTHHmmssZ")
    $target = Join-Path $OutputDir "custom_amazonrobot_$stamp.dump"
    & pg_dump "--dbname=$($env:DATABASE_URL)" "--schema=custom_amazonrobot" "--format=custom" "--no-owner" "--no-acl" "--file=$target"
    if ($LASTEXITCODE -ne 0) { throw "pg_dump falhou com código $LASTEXITCODE" }
    $hash = (Get-FileHash -Path $target -Algorithm SHA256).Hash.ToLowerInvariant()
    Write-Output (@{ status = "validated"; file = $target; sha256 = $hash; schema = "custom_amazonrobot" } | ConvertTo-Json -Compress)
    exit 0
}

if (-not $DumpFile -or -not (Test-Path $DumpFile)) {
    throw "DumpFile válido é obrigatório para $Action."
}

$hashCheck = (Get-FileHash -Path $DumpFile -Algorithm SHA256).Hash.ToLowerInvariant()

if ($Action -eq "verify-dump") {
    & pg_restore "--list" $DumpFile | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "pg_restore --list falhou com código $LASTEXITCODE" }
    Write-Output (@{ status = "dump_readable"; file = $DumpFile; sha256 = $hashCheck } | ConvertTo-Json -Compress)
    exit 0
}

if ($Action -eq "restore-dry-run") {
    & pg_restore "--list" "--schema=custom_amazonrobot" $DumpFile | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "pg_restore --list falhou com código $LASTEXITCODE" }
    Write-Output (@{ status = "consistent_dry_run"; file = $DumpFile; sha256 = $hashCheck; external_actions_replayed = $false } | ConvertTo-Json -Compress)
    exit 0
}

if ($Action -eq "restore") {
    & pg_restore "--dbname=$($env:DATABASE_URL)" "--schema=custom_amazonrobot" "--clean" "--if-exists" "--no-owner" "--no-acl" $DumpFile
    if ($LASTEXITCODE -ne 0) { throw "pg_restore falhou com código $LASTEXITCODE" }
    Write-Output (@{ status = "consistent"; file = $DumpFile; sha256 = $hashCheck; external_actions_replayed = $false } | ConvertTo-Json -Compress)
}
