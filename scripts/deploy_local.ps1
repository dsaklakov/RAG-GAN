$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
  Write-Error "Python was not found. Install Python 3.10+ from https://www.python.org/downloads/ and check 'Add python.exe to PATH'."
}

python -c "import pydantic" 2>$null
if ($LASTEXITCODE -ne 0) {
  Write-Host "Installing minimal demo dependency: pydantic"
  python -m pip install "pydantic>=2.7.0"
}

python -m backend.seed_examples
if (-not $env:PORT) { $env:PORT = "8000" }
Write-Host ""
Write-Host "Awareness RAG demo will be available at http://localhost:$env:PORT"
Write-Host "Press Ctrl+C to stop the server."
Write-Host ""
python -m backend.app.local_server
