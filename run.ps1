param([int]$Port = 8000, [switch]$SkipInstall, [switch]$SkipBuild)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
function Assert-Exit([string]$Step) {
    if ($LASTEXITCODE -ne 0) { throw "Falha em: $Step" }
}
if (-not (Test-Path -LiteralPath '.env')) { throw 'Configure o .env na raiz do projeto.' }
Get-Content -LiteralPath '.env' -Encoding UTF8 | ForEach-Object {
    $line = $_.Trim()
    if (-not $line -or $line.StartsWith('#') -or ($line -notmatch '=')) { return }
    $parts = $line -split '=', 2
    $key = $parts[0].Trim()
    $value = $parts[1].Trim().Trim('"').Trim("'")
    if ($key -and -not (Test-Path "Env:$key")) {
        Set-Item -Path "Env:$key" -Value $value
    }
}
if (-not $SkipInstall) {
    python -m pip install -r requirements.txt
    Assert-Exit 'dependências Python'
}
if (-not $SkipBuild) {
    Push-Location app/web
    try {
        npm ci
        Assert-Exit 'dependências frontend'
        npm run build
        Assert-Exit 'build frontend'
    } finally { Pop-Location }
}
$env:PYTHONPATH = "$PSScriptRoot\src;$PSScriptRoot"
python -m team_amazon.persistence migrate
Assert-Exit 'migração custom_amazonrobot'
Write-Host "Team Amazon: http://127.0.0.1:$Port"
python -m uvicorn team_amazon.api:app --host 127.0.0.1 --port $Port --no-access-log
Assert-Exit 'servidor'
