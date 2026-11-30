# Windows local deploy helper (Docker Desktop + Compose)
# Run from repo root in PowerShell:
#   .\scripts\deploy-windows.ps1

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$ComposeFile = Join-Path $Root "docker\docker-compose.yml"
$EnvFile = Join-Path $Root ".env"

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
  Write-Error "docker not found. Install Docker Desktop for Windows and ensure it is running."
}

if (-not (Test-Path $EnvFile)) {
  Copy-Item (Join-Path $Root ".env.example") $EnvFile
  Write-Host "[deploy] created .env from .env.example — edit secrets before production use."
}

New-Item -ItemType Directory -Force -Path (Join-Path $Root "backups") | Out-Null

Write-Host "[deploy] building and starting stack..."
docker compose -f $ComposeFile --env-file $EnvFile up -d --build

$ApiPort = 8741
if (Test-Path $EnvFile) {
  $line = Select-String -Path $EnvFile -Pattern '^APP_PORT=' | Select-Object -First 1
  if ($line) { $ApiPort = ($line.Line -split '=', 2)[1].Trim() }
}

Write-Host "[deploy] waiting for API health on port $ApiPort ..."
$ok = $false
for ($i = 0; $i -lt 60; $i++) {
  try {
    $resp = Invoke-WebRequest -Uri "http://127.0.0.1:$ApiPort/health" -UseBasicParsing -TimeoutSec 3
    if ($resp.StatusCode -eq 200) { $ok = $true; break }
  } catch {
    Start-Sleep -Seconds 2
  }
}
if ($ok) {
  Write-Host "[deploy] API healthy"
} else {
  Write-Warning "[deploy] API health check timed out — inspect: docker compose -f docker/docker-compose.yml logs api"
}

docker compose -f $ComposeFile --env-file $EnvFile ps
Write-Host ""
Write-Host "Web:  http://127.0.0.1:3847/login"
Write-Host "API:  http://127.0.0.1:$ApiPort/docs"
Write-Host "Backup (Git Bash / WSL): ./scripts/backup-postgres.sh"
