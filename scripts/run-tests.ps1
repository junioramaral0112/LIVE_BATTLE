# Live Battle — roda a suíte de testes do backend
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location "$root\backend"
& .\venv\Scripts\python.exe -m pytest tests -v
