<#
.SYNOPSIS
  Reproduz um ensaio isolado de backup/restore usando um PostgreSQL efêmero.
  O container é descartável e não acessa o Supabase configurado no .env.
#>
param(
    [string]$ContainerName = "amazonrobot-ops-restore-$PID",
    [switch]$ApplyProjectMigrations
)

$ErrorActionPreference = "Stop"
$started = Get-Date
$image = "postgres:16-alpine"
$password = "ops_test_only"
docker rm -f $ContainerName 2>$null | Out-Null
try {
    docker run -d --name $ContainerName -e "POSTGRES_PASSWORD=$password" -e "POSTGRES_DB=ops_source" $image | Out-Null
    $ready = $false
    for ($i = 0; $i -lt 45; $i++) {
        docker exec $ContainerName pg_isready -U postgres -d ops_source 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) { $ready = $true; break }
        Start-Sleep -Seconds 1
    }
    if (-not $ready) { throw "POSTGRES_NOT_READY" }
    if ($ApplyProjectMigrations) {
        docker exec $ContainerName psql -U postgres -d ops_source -v ON_ERROR_STOP=1 -c "CREATE ROLE anon; CREATE ROLE authenticator; CREATE ROLE service_role;" | Out-Null
        if ($LASTEXITCODE -ne 0) { throw "MIGRATION_ROLE_SETUP_FAILED" }
        $migrationDir = Join-Path (Split-Path $PSScriptRoot -Parent) "src/team_amazon/migrations"
        foreach ($migration in Get-ChildItem $migrationDir -Filter "*.sql" | Sort-Object Name) {
            $remoteSql = "/tmp/$($migration.Name)"
            docker cp $migration.FullName "${ContainerName}:$remoteSql" | Out-Null
            if ($LASTEXITCODE -ne 0) { throw "MIGRATION_COPY_FAILED:$($migration.Name)" }
            docker exec $ContainerName psql -U postgres -d ops_source -v ON_ERROR_STOP=1 -f $remoteSql | Out-Null
            if ($LASTEXITCODE -ne 0) { throw "MIGRATION_FAILED:$($migration.Name)" }
        }
    }
    docker exec $ContainerName psql -U postgres -d ops_source -v ON_ERROR_STOP=1 -c "CREATE SCHEMA IF NOT EXISTS custom_amazonrobot; CREATE TABLE custom_amazonrobot.restore_probe(id integer primary key, marker text not null); INSERT INTO custom_amazonrobot.restore_probe VALUES (1,'ops-restore-ok');" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "SOURCE_PROBE_SETUP_FAILED" }
    docker exec $ContainerName pg_dump -U postgres -d ops_source --schema=custom_amazonrobot --format=custom --no-owner --no-acl --file=/tmp/ops.dump | Out-Null
    docker exec $ContainerName psql -U postgres -d postgres -v ON_ERROR_STOP=1 -c "CREATE DATABASE ops_restore;" | Out-Null
    docker exec $ContainerName psql -U postgres -d ops_restore -v ON_ERROR_STOP=1 -c "CREATE SCHEMA IF NOT EXISTS custom_amazonrobot;" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "RESTORE_SCHEMA_SETUP_FAILED" }
    docker exec $ContainerName pg_restore -U postgres -d ops_restore --schema=custom_amazonrobot --no-owner --no-acl /tmp/ops.dump | Out-Null
    $marker = (docker exec $ContainerName psql -U postgres -d ops_restore -tAc "SELECT marker FROM custom_amazonrobot.restore_probe").Trim()
    if ($marker -ne "ops-restore-ok") { throw "RESTORE_MARKER_MISMATCH" }
    $elapsed = [math]::Round(((Get-Date) - $started).TotalSeconds, 3)
    [ordered]@{ status = "consistent"; backup = "validated"; restore = "consistent"; external_actions_replayed = $false; marker = $marker; elapsed_seconds = $elapsed } | ConvertTo-Json -Compress
}
finally {
    docker rm -f $ContainerName 2>$null | Out-Null
}
