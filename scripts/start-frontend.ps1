# Live Battle — inicia o dashboard em modo desenvolvimento (Vite)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location "$root\frontend"
npm run dev
