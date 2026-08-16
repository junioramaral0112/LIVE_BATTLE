# Live Battle — Desenvolvimento

## Fluxo de trabalho

1. Backend rodando (`scripts/start-backend.ps1` ou `python -m app.main`).
2. Frontend em dev (`scripts/start-frontend.ps1` — Vite com proxy para :8000).
3. Edite e veja em tempo real.

## Testes

```powershell
cd backend
venv\Scripts\python.exe -m pytest tests -v      # 42 testes
```

Cobertura dos testes:

- **Rule Engine**: prioridade `gift_id` → nome exato → nome normalizado, regras desabilitadas, sem substring, pontos, multiplicador, combos (quantity).
- **Vote Engine**: acumulação de votos/ranking, gift desconhecido, combo, ranking com <3 usuários, snapshot completo.
- **WebSocket**: snapshot ao conectar, atualização de voto/join, desconexão limpa, reconexão com estado atual, heartbeat, rejeição de origem, public_id inexistente.
- **API**: registro/login, 401 sem token, isolamento entre usuários (404), CRUD de battles/rules, lifecycle da live (pause/resume/reset/finish), histórico, upload, planos.
- **Persistência**: rebuild do estado após "restart", reset preserva a sessão, finish preserva histórico.

Os testes usam banco SQLite temporário e **nunca** conectam no TikTok.

## Simulando eventos

Sem live real, use o simulador do dashboard (aba **Controle da Live**) ou a API:

```powershell
# login e token
$token = (irm -Method Post http://localhost:8000/api/auth/login -ContentType application/json -Body '{"email":"demo@livebattle.app","password":"demo1234"}').token
$h = @{ Authorization = "Bearer $token" }

# iniciar live na battle 1 e simular gift Rose (5 pts p/ Lula)
$live = irm -Method Post http://localhost:8000/api/battles/1/live/start -Headers $h
irm -Method Post "http://localhost:8000/api/lives/$($live.public_id)/simulate" -Headers $h -ContentType application/json -Body '{"gift_name":"Rose","username":"joao"}'
```

## Testando o overlay manualmente

1. Inicie a live e copie a URL do overlay.
2. Abra no navegador — deve mostrar 🟢 LIVE e o snapshot.
3. Envie gifts pelo simulador e veja o placar/ranking/efeitos atualizarem.
4. Derube o backend (`Ctrl+C`) — o overlay mostra CONEXÃO PERDIDA e reconecta sozinho quando o backend voltar.
5. Reinicie o backend com a live ativa — o placar é reconstruído do banco (persistência).

## Logs

`logs/livebattle.log` (rotativo, 5 MB × 3) registra os eventos principais:

```
LIVE_STARTED / LIVE_ENDED / LIVE_RESET
GIFT_RECEIVED / VOTE_REGISTERED
OVERLAY_CONNECTED / OVERLAY_DISCONNECTED / OVERLAY_REJECTED / OVERLAY_TIMEOUT
TIKTOK_CONNECTED / TIKTOK_DISCONNECTED / TIKTOK_OFFLINE / TIKTOK_ERROR
SEED_DEMO_USER / LIVE_STATE_REBUILT
```

Nenhum segredo é registrado.

## Convenções

- Nomes de tabelas/colunas em inglês; mensagens de log em inglês; UI em português.
- O overlay é vanilla JS (sem build) — edite `backend/app/templates/overlay.html` e recarregue a página.
- Novos eventos de live: adicione em `engine/events.py` + tradução no provider + regra em `engine/rules.py`.
- Novos templates: crie `templates/<slug>/manifest.json` com `teams` e `gift_rules`.
