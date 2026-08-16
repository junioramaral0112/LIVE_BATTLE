# Live Battle — inicia o backend (API + WebSocket + overlay + dashboard buildado)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location "$root\backend"
& .\venv\Scripts\python.exe -m app.main
