# Live Battle — Setup

## Pré-requisitos

- Python 3.11+ (testado em 3.14)
- Node.js 18+ e npm
- Git

## 1. Backend

```powershell
cd D:\LiveBattle\backend
python -m venv venv
venv\Scripts\activate            # PowerShell
pip install -r requirements.txt
copy .env.example .env           # e ajuste os valores abaixo
```

### Variáveis de ambiente (`.env`)

| Variável | Descrição | Padrão |
|---|---|---|
| `ENV` | `development` ou `production` | development |
| `HOST` / `PORT` | Endereço do servidor | 0.0.0.0 / 8000 |
| `SECRET_KEY` | Chave JWT — **troque em produção** (`openssl rand -hex 32`) | valor de dev |
| `DATABASE_URL` | `sqlite:///../storage/livebattle.db` (dev) ou `postgresql+psycopg2://…` (prod) | SQLite |
| `TIKTOK_USER` | Username TikTok do streamer (opcional — sem ele só o simulador funciona) | vazio |
| `ALLOWED_ORIGINS` | Origens permitidas no WS do overlay, separadas por vírgula (vazio = dev: localhost/file://) | vazio |
| `CORS_ORIGINS` | Origens do dashboard em dev | http://localhost:5173 |
| `DEMO_EMAIL` / `DEMO_PASSWORD` | Conta demo criada no primeiro start | demo@livebattle.app / demo1234 |
| `LOG_LEVEL` | INFO / DEBUG | INFO |

## 2. Frontend (desenvolvimento)

```powershell
cd D:\LiveBattle\frontend
npm install
npm run dev        # http://localhost:5173 (proxy p/ backend :8000)
```

## 3. Executar

```powershell
# Opção A — script
.\scripts\start-backend.ps1
.\scripts\start-frontend.ps1

# Opção B — manual
cd backend
venv\Scripts\python.exe -m app.main        # python server.py do MVP → agora é python -m app.main
# ou: uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## 4. Primeiro acesso

1. Abra http://localhost:5173.
2. Entre com `demo@livebattle.app` / `demo1234` (ou crie sua conta).
3. A battle demo **Lula x Bolsonaro** já existe com 10 Gift Rules.
4. Dashboard → battle → **INICIAR LIVE** → **ABRIR OVERLAY**.

## 5. Verificações rápidas

- **API docs (Swagger):** http://localhost:8000/docs
- **Health:** http://localhost:8000/api/health
- **Logs:** `D:\LiveBattle\logs\livebattle.log`
- **Banco local:** `D:\LiveBattle\storage\livebattle.db` (SQLite)
