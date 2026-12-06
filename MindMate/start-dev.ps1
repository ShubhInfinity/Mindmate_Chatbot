# Start both MindMate Python FastAPI backend (port 8000) and Next.js frontend (port 3000)
$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonExe = Join-Path $ProjectRoot "backend\.venv\Scripts\python.exe"

if (-not (Test-Path $PythonExe)) {
  Write-Error "Python virtual environment not found at $PythonExe"
}

$NodeDir = Join-Path $env:LOCALAPPDATA "Programs\nodejs"
if (Test-Path $NodeDir) {
  $env:Path = "$NodeDir;$env:Path"
}

Write-Host "Starting MindMate FastAPI backend on http://127.0.0.1:8000 ..." -ForegroundColor Green
$backendProc = Start-Process -FilePath $PythonExe `
  -ArgumentList "-m", "uvicorn", "backend.app.main:app", "--host", "127.0.0.1", "--port", "8000", "--reload" `
  -WorkingDirectory $ProjectRoot `
  -PassThru

try {
  Write-Host "Starting MindMate Next.js frontend on http://localhost:3000 ..." -ForegroundColor Cyan
  Set-Location $ProjectRoot
  pnpm.cmd dev
} finally {
  if ($backendProc -and -not $backendProc.HasExited) {
    Write-Host "Stopping MindMate FastAPI backend..." -ForegroundColor Yellow
    Stop-Process -Id $backendProc.Id -Force -ErrorAction SilentlyContinue
  }
}
