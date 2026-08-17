# Live Battle — Deploy (produção)

## Topologia recomendada

```
GitHub: junioramaral0112/LIVE_BATTLE (branch deploy/production)
   │
   ├──▶ VERCEL (frontend estático — frontend/dist)
   │      Dashboard: https://livebattle-XXX.vercel.app
   │      Env: VITE_API_URL, VITE_OVERLAY_URL (apontam para o Railway)
   │
   └──▶ RAILWAY (backend persistente — processo de longa duração)
          FastAPI + WebSocket + TikTokLive + SQLite em VOLUME /data
          https://livebattle-production.up.railway.app
          ├── /health            (healthcheck do Railway)
          ├── /api/...           (REST autenticada)
          ├── /ws/overlay/{id}   (WebSocket do overlay — wss automático)
          ├── /overlay/{id}      (página do overlay Battle Pro)
          └── /assets, /uploads  (imagens/áudio)
```

**Por que o backend NÃO pode ser serverless (Vercel Functions):**
- o **TikTokLive** precisa de um processo persistente mantendo o WebSocket com a live aberto por horas;
- o **WebSocket do overlay** (`/ws`) exige conexões de longa duração — serverless congela/derruba;
- o **estado quente das lives** (placar em memória, reconstruído do SQLite) vive no processo (1 worker);
- o **SQLite** precisa de volume persistente (container é efêmero).

## 1. Backend — Railway (configuração manual, passo a passo)

> Preparado: `Dockerfile` + `railway.json` (healthcheck `/health`, restart ON_FAILURE) já estão no repo.

1. Crie a conta em **railway.com** (login com GitHub).
2. **New Project → Deploy from GitHub** → selecione `junioramaral0112/LIVE_BATTLE`.
3. Branch: `deploy/production` (ou `main` após o merge).
4. **Volume:** aba *Volumes* do serviço → **Add Volume** → Mount Path: **`/data`** (obrigatório — o SQLite e os uploads vivem lá).
5. **Variables** (aba do serviço):

| Variável | Valor |
|---|---|
| `ENV` | `production` |
| `PORT` | (o Railway injeta automaticamente — não definir) |
| `SECRET_KEY` | `openssl rand -hex 32` (gerar e colar) |
| `DATABASE_URL` | `sqlite:////data/livebattle.db` |
| `STORAGE_DIR` | `/data` |
| `ASSETS_DIR` | `/app/assets` (padrão da imagem) |
| `TEMPLATES_DIR` | `/app/templates` (padrão da imagem) |
| `TIKTOK_USER` | username TikTok do streamer (ou configurar depois no Perfil do dashboard) |
| `ALLOWED_ORIGINS` | (vazio por ora — o `Origin: null` do OBS/LIVE Studio é sempre aceito; o acesso é protegido pelo `public_id`) |
| `CORS_ORIGINS` | a URL do dashboard no Vercel (ex.: `https://livebattle-XXX.vercel.app`) — adicionar após o deploy do Vercel |
| `DEMO_EMAIL` / `DEMO_PASSWORD` | troque a senha demo ou remova em produção |

6. **Deploy** → o deployment só fica **Active** quando `/health` responder 200.
7. Em **Settings → Networking** pegue o domínio público: `https://SEU-SERVICO.up.railway.app`.

### Validação do Railway

```bash
curl https://SEU-SERVICO.up.railway.app/health   # {"status":"ok"}
curl https://SEU-SERVICO.up.railway.app/api/health
```

## 2. Frontend — Vercel

1. Na Vercel: **Add New Project** → importar `junioramaral0112/LIVE_BATTLE`.
2. Framework: **Vite** · Root Directory: `frontend` · Build: `npm run build` · Output: `frontend/dist`.
3. Environment Variables:
   - `VITE_API_URL=https://SEU-SERVICO.up.railway.app`
   - `VITE_OVERLAY_URL=https://SEU-SERVICO.up.railway.app`
4. Deploy. Após pegar a URL do Vercel, adicionar `CORS_ORIGINS` no Railway e redeployar.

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
