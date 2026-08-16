# Live Battle — verificação E2E contra o servidor local (http://localhost:8000)
# Uso: .\scripts\e2e-check.ps1            (fluxo completo)
#      .\scripts\e2e-check.ps1 -OnlyPersistence   (após restart do backend)
param([switch]$OnlyPersistence)
$ErrorActionPreference = "Stop"
$base = "http://localhost:8000"
$stateFile = Join-Path $env:TEMP "livebattle_e2e.json"

$reg = Invoke-RestMethod -Method Post -Uri "$base/api/auth/login" -ContentType "application/json" -Body '{"email":"demo@livebattle.app","password":"demo1234"}'
$hdr = @{ Authorization = "Bearer $($reg.token)" }

if ($OnlyPersistence -and (Test-Path $stateFile)) {
    $st = Get-Content $stateFile | ConvertFrom-Json
    $publicId = $st.public_id
    Write-Output "== PERSISTENCIA (apos restart): lendo estado de $publicId =="
    $snap = Invoke-RestMethod "$base/api/public/lives/$publicId"
    Write-Output "  status: $($snap.session.status)"
    Write-Output "  total_points: $($snap.total_points)  total_gifts: $($snap.total_gifts)"
    $snap.top_supporters | ForEach-Object { Write-Output "  top: @$($_.username) $($_.points) pts" }
    $snap.teams | ForEach-Object { Write-Output "  equipe $($_.name): $($snap.scores[[string]$_.id]) pts" }
    exit 0
}

# ── Battle demo + regras ──
$battles = Invoke-RestMethod "$base/api/battles" -Headers $hdr
$demo = $battles | Where-Object { $_.template_slug -eq "lula-x-bolsonaro" } | Select-Object -First 1
Write-Output "TESTE 1 - Battle demo: $($demo.name) | equipes: $($demo.teams.Count) | regras: $($demo.gift_rules.Count)"
Write-Output "TESTE 2 - Gift Rules:"
$demo.gift_rules | ForEach-Object {
    $t = $demo.teams | Where-Object { $_.id -eq $_.team_id }
    Write-Output "   $($_.gift_name) -> $($t.name) +$($_.points)"
}

# ── Live ──
$live = Invoke-RestMethod -Method Post "$base/api/battles/$($demo.id)/live/start" -Headers $hdr
$publicId = $live.public_id
Write-Output "LIVE: public_id=$publicId"

# ── TESTE 3/4: simular gifts ──
function Sim([string]$gift, [string]$user, [int]$qty = 1) {
    $body = @{ gift_name = $gift; username = $user; quantity = $qty } | ConvertTo-Json
    Invoke-RestMethod -Method Post "$base/api/lives/$publicId/simulate" -Headers $hdr -ContentType "application/json" -Body $body | Out-Null
}
Sim "Rose" "joao"
Sim "Rose" "maria"
Sim "TikTok" "pedro"
Sim "Galaxy" "maria"
Sim "Rose" "joao" 5

$snap = Invoke-RestMethod "$base/api/public/lives/$publicId"
Write-Output "TESTE 3 - Rose -> Lula: pontos Lula esperado 10+750+25=785"
Write-Output "TESTE 4 - TikTok -> Bolsonaro: +5"
$snap.teams | ForEach-Object { Write-Output "   $($_.name): $($snap.scores[[string]$_.id]) pts ($($snap.votes[[string]$_.id]) votos)" }
Write-Output "   TOTAL: $($snap.total_points) pts / $($snap.total_gifts) gifts"
Write-Output "TESTE 5 - Ranking:"
$snap.top_supporters | ForEach-Object { Write-Output "   @$($_.username): $($_.points) pts ($($_.gifts) gifts)" }

# ── TESTE 6: página do overlay ──
$page = Invoke-WebRequest "$base/overlay/$publicId" -UseBasicParsing
$okContent = ($page.Content -match "PRESENTE = VOTO") -and ($page.Content -match $publicId)
Write-Output "TESTE 6 - Overlay page: HTTP $($page.StatusCode) | conteudo ok: $okContent"

# ── Salva estado para os passos seguintes (WS / restart) ──
@{ public_id = $publicId; token = $reg.token } | ConvertTo-Json | Set-Content $stateFile -Encoding utf8
Write-Output "ESTADO salvo em $stateFile"
