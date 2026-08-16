# Live Battle — builda o dashboard para produção (servido pelo backend em /)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location "$root\frontend"
npm run build
