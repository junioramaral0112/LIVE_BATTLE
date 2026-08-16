# Live Battle — Deploy (preparação para produção)

## Arquitetura de execução

- Backend FastAPI servindo API + WebSocket + overlay + dashboard buildado.
- **1 worker obrigatório** (`uvicorn --workers 1`): o estado quente das lives é por processo.
  Cada voto é persistido e reconstruído no startup — reiniciar não zera o placar.
- Banco: SQLite para começar; PostgreSQL quando necessário (mesma camada ORM).

## Passo a passo (servidor Linux / VPS)

```bash
# 1. Código
git clone <seu-repo> /opt/livebattle
cd /opt/livebattle

# 2. Backend
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 3. Banco PostgreSQL (recomendado em produção)
#    export DATABASE_URL="postgresql+psycopg2://user:pass@localhost:5432/livebattle"
#    pip install psycopg2-binary
#    (as tabelas são criadas automaticamente no start)

# 4. Frontend build
cd ../frontend && npm ci && npm run build
#    o backend serve o dist/ automaticamente quando ele existe

# 5. Executar (systemd)
gunicorn -k uvicorn.workers.UvicornWorker -w 1 app.main:app --bind 0.0.0.0:8000
```

## Configuração obrigatória em produção

| Item | Ação |
|---|---|
| `SECRET_KEY` | Trocar por `openssl rand -hex 32` |
| `ENV` | `production` |
| `ALLOWED_ORIGINS` | Definir a origem exata do dashboard (ex.: `https://app.livebattle.com`) |
| HTTPS | Obrigatório — o overlay usa `wss://` automaticamente quando a página é HTTPS |
| Reverse proxy | Nginx/Caddy com upgrade de WebSocket para `/ws` |

## Checklist de segurança

- [ ] `.env` fora do versionamento e com secrets fortes
- [ ] HTTPS em todo o domínio
- [ ] `ALLOWED_ORIGINS` definido
- [ ] Firewall: apenas 80/443 (e 8000 via proxy)
- [ ] Backups do banco (`storage/` local ou dump do Postgres)
- [ ] Logs monitorados (`logs/livebattle.log`)

## Limitações conhecidas desta versão

- **TikTok**: conexão via biblioteca de terceiros (TikTokLive) — não oficial; pode quebrar com mudanças do protocolo.
- **1 worker**: escalar horizontalmente exigiria mover o estado quente para Redis/pub-sub (roadmap).
- **Cobrança**: planos modelados (Creator/Pro), gateway ainda não implementado.
- **Rate limiting**: proteção básica via JWT/origin; hardening adicional em escala (roadmap).
