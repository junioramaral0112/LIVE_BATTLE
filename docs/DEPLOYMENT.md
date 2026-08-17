# Live Battle — Deploy (produção)

## Topologia recomendada

```
GitHub: junioramaral0112/LIVE_BATTLE
   │
   ├──▶ VERCEL (frontend estático — frontend/dist)
   │      Dashboard: https://livebattle.vercel.app
   │      Env: VITE_API_URL, VITE_OVERLAY_URL (apontam para o backend)
   │
   └──▶ BACKEND PERSISTENTE (VPS/VM com processo de longa duração)
          FastAPI + WebSocket + TikTokLive + SQLite (com backup)
          https://api.SEU-DOMINIO.com
          ├── /health            (health check)
          ├── /api/...           (REST autenticada)
          ├── /ws/overlay/{id}   (WebSocket do overlay)
          ├── /overlay/{id}      (página do overlay Battle Pro)
          ├── /assets, /uploads  (imagens/áudio)
          └── /docs              (Swagger)
```

**Por que o backend NÃO pode ser serverless (Vercel Functions):**
- o **TikTokLive** precisa de um processo persistente mantendo o WebSocket com a live aberto por horas;
- o **WebSocket do overlay** (`/ws`) exige conexões de longa duração — serverless congela/derruba;
- o **estado quente das lives** (placar em memória, reconstruído do SQLite) vive no processo (1 worker);
- o **SQLite** precisa de filesystem persistente (serverless tem filesystem efêmero).

Não sacrificar o TikTokLive para caber na Vercel.

## 1. Backend (VPS ou VM persistente)

```bash
cd /opt/livebattle
git clone https://github.com/junioramaral0112/LIVE_BATTLE.git .
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # e configure abaixo
python -m app.main     # ou via systemd (exemplo abaixo)
```

### Variáveis obrigatórias em produção (backend `.env`)

| Variável | Valor de produção |
|---|---|
| `ENV` | `production` |
| `SECRET_KEY` | **obrigatório trocar** — `openssl rand -hex 32` (NUNCA o default de dev) |
| `DATABASE_URL` | SQLite persistente em disco real: `sqlite:///../storage/livebattle.db` (a pasta storage fica FORA de qualquer filesystem efêmero) — ou PostgreSQL |
| `TIKTOK_USER` | username TikTok do streamer (ou configure no Perfil do dashboard) |
| `ALLOWED_ORIGINS` | origens extras permitidas no WS (o `Origin: null` do OBS/LIVE Studio é SEMPRE aceito — o overlay é somente leitura, protegido pelo `public_id`) |
| `CORS_ORIGINS` | origem do dashboard no Vercel (ex.: `https://livebattle.vercel.app`) |
| `DEMO_EMAIL` / `DEMO_PASSWORD` | em produção, troque a senha demo ou remova o seed |

### systemd (exemplo)

```ini
[Unit]
Description=Live Battle backend
After=network.target

[Service]
WorkingDirectory=/opt/livebattle/backend
ExecStart=/opt/livebattle/backend/venv/bin/python -m app.main
Restart=always
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
```

### HTTPS + WSS (Caddy — recomendado pela simplicidade)

```
api.SEU-DOMINIO.com {
    reverse_proxy 127.0.0.1:8000
}
```

O Caddy emite certificado automaticamente. O overlay usa `wss://` sozinho quando a página é HTTPS.

## 2. Frontend (Vercel)

1. Na Vercel: **Add New Project** → importar `junioramaral0112/LIVE_BATTLE`.
2. Framework: **Vite** · Root Directory: `frontend` · Build: `npm run build` · Output: `frontend/dist`.
3. Environment Variables:
   - `VITE_API_URL=https://api.SEU-DOMINIO.com`
   - `VITE_OVERLAY_URL=https://api.SEU-DOMINIO.com`
4. Deploy. **Nenhum localhost no código** — as URLs vêm dessas variáveis no build.

> O overlay NÃO é servido pelo Vercel: ele vive no backend (mesmo host do WebSocket),
> que injeta o `public_id` e serve `/assets`. O dashboard apenas gera o link.

## 3. TikTok LIVE Studio

1. Backend no ar → Dashboard → battle → **INICIAR LIVE** (logs: `TIKTOK_CONNECTED`).
2. **COPIAR URL** do overlay: `https://api.SEU-DOMINIO.com/overlay/{public_id}`.
3. No LIVE Studio: **Adicionar origem → Vincular** → colar a URL.
4. Resolução da fonte: 1920×1080 (16:9).
5. Iniciar a transmissão e enviar um presente real para validar o pipeline completo.

## Checklist de segurança

- [ ] `SECRET_KEY` forte e fora do git (`.env` gitignored)
- [ ] HTTPS em backend e frontend
- [ ] `ALLOWED_ORIGINS`/`CORS_ORIGINS` definidos
- [ ] Firewall: apenas 80/443 no backend
- [ ] Backup do `storage/livebattle.db` (cron, diário)
- [ ] Logs monitorados (`logs/livebattle.log`)
- [ ] 1 worker (estado quente é por processo)

## Limitações conhecidas

- TikTok: biblioteca de terceiros (TikTokLive 6.6.5) — não oficial; pode quebrar com mudanças do protocolo.
- 1 worker: escalar exige mover o estado quente para Redis/pub-sub (roadmap).
- Cobrança: planos Creator/Pro modelados; gateway ainda não implementado.
