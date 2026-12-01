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
  Write-Host "=== [1/6] TypeScript typecheck ==="
  Push-Location $RepoRoot
  try {
    cmd /c "corepack pnpm typecheck"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "=== [2/6] TypeScript unit & contrast tests ==="
    cmd /c "corepack pnpm test"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "=== [3/6] Desktop UI production build ==="
    cmd /c "corepack pnpm build"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
  } finally {
    Pop-Location
  }

  Write-Host "=== [4/6] Python speech-runtime lint (ruff) ==="
  Push-Location $RuntimeDir
  try {
    uv run --extra dev ruff check src tests
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "=== [5/6] Python unit, security & real Kokoro integration tests ==="
    uv run --extra dev pytest -v
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
  } finally {
    Pop-Location
  }

  $TauriDir = Join-Path $RepoRoot "apps\desktop\src-tauri"
  $CargoBin = Join-Path $env:USERPROFILE ".cargo\bin"
  if (Test-Path $CargoBin) { $env:Path = "$CargoBin;$env:Path" }
  if ((Test-Path $TauriDir) -and (Get-Command cargo -ErrorAction SilentlyContinue)) {
    Write-Host "=== [6/7] Rust Tauri 2 native desktop shell (cargo test & check) ==="
    Push-Location $TauriDir
    try {
      cargo test
      if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    } finally {
      Pop-Location
    }
  } else {
    Write-Host "=== [6/7] Rust Tauri 2 check skipped (cargo not found) ==="
  }

  $PySdkDir = Join-Path $RepoRoot "packages\sdk-python"
  if (Test-Path $PySdkDir) {
    Write-Host "=== [7/7] Python SDK (ajphone) lint & tests ==="
    Push-Location $PySdkDir
    try {
      uv run --extra dev ruff check src tests
      if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
      uv run --extra dev pytest -v
      if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    } finally {
      Pop-Location
    }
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
