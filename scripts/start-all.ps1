# Live Battle — modo DESENVOLVIMENTO completo (backend :8000 + dashboard :5173)
# Para produção local (tudo em :8000), use apenas .\scripts\start-backend.ps1
$root = Split-Path -Parent $PSScriptRoot

Write-Host "== Live Battle (dev) ==" -ForegroundColor Cyan
Write-Host "Backend   -> http://localhost:8000  (API, overlay, imagens)"
Write-Host "Dashboard -> http://localhost:5173  (Vite com hot reload)"

Start-Process powershell -ArgumentList "-NoExit", "-File", "$root\scripts\start-backend.ps1"
Start-Process powershell -ArgumentList "-NoExit", "-File", "$root\scripts\start-frontend.ps1"
