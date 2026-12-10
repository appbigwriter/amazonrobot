<#
.SYNOPSIS
Invoca Docker Compose sem interpretar o .env como arquivo de interpolação.

O Compose ainda carrega o .env como env_file raw definido no serviço.
Isso evita que tokens JWT contendo `$` sejam tratados como variáveis.
#>
$ErrorActionPreference = 'Stop'
$previous = [Environment]::GetEnvironmentVariable('COMPOSE_DISABLE_ENV_FILE', 'Process')
$env:COMPOSE_DISABLE_ENV_FILE = '1'
$exitCode = 0
try {
    & docker compose @args
    $exitCode = $LASTEXITCODE
} finally {
    if ($null -eq $previous) {
        Remove-Item Env:COMPOSE_DISABLE_ENV_FILE -ErrorAction SilentlyContinue
    } else {
        $env:COMPOSE_DISABLE_ENV_FILE = $previous
    }
}
exit $exitCode
