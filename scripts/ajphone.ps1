param(
  [Parameter(Position = 0)]
  [string]$Command = "status",
  [Parameter(ValueFromRemainingArguments = $true)]
  [string[]]$Rest
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$RuntimeDir = Join-Path $RepoRoot "services\speech-runtime"

if ($Command -eq "check") {
  Write-Host "=== [1/5] TypeScript typecheck ==="
  Push-Location $RepoRoot
  try {
    cmd /c "corepack pnpm typecheck"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "=== [2/5] TypeScript unit & contrast tests ==="
    cmd /c "corepack pnpm test"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "=== [3/5] Desktop UI production build ==="
    cmd /c "corepack pnpm build"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
  } finally {
    Pop-Location
  }

  Write-Host "=== [4/5] Python speech-runtime lint (ruff) ==="
  Push-Location $RuntimeDir
  try {
    uv run --extra dev ruff check src tests
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "=== [5/5] Python unit, security & real Kokoro integration tests ==="
    uv run --extra dev pytest -v
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
  } finally {
    Pop-Location
  }
  Write-Host "=== ajphone check PASSED ==="
  exit 0
}

Push-Location $RuntimeDir
try {
  uv run ajphone $Command @Rest
  exit $LASTEXITCODE
} finally {
  Pop-Location
}
