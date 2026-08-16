# ⚡ LIVE BATTLE

**Engine de interação para transmissões ao vivo.**

O Live Battle transforma eventos da live em jogo. O primeiro mecanismo:

> **🎁 GIFT = VOTO**

O espectador envia um presente no TikTok → a engine identifica o presente → consulta a regra configurada → soma pontos para a equipe → atualiza placar, ranking e overlay em tempo real.

Não é só um overlay: é uma **engine** (EVENTOS → REGRAS → AÇÕES → JOGO) e o overlay é a interface visual dela.

---

## ✨ Funcionalidades

- **Battle Engine**: crie qualquer batalha — Azul × Vermelho, Dragão × Fênix, Brasil × Argentina.
- **Gift Rules dinâmicas**: configure quais presentes votam em qual equipe e quantos pontos valem (por `gift_id` → nome exato → nome normalizado).
- **Live Sessions**: cada transmissão vira uma sessão com histórico completo (placar final, duração, top supporters, gifts/min, pontos/min).
- **Overlay premium** (somente leitura): placar, barra de proporção, ranking 🥇🥈🥉, último gift, efeitos (explosão/glow/som), indicador 🟢 LIVE / 🟠 RECONNECTING.
- **Tempo real robusto**: WebSocket com snapshot ao conectar, heartbeat ping/pong, reconexão automática com backoff exponencial.
- **Persistência**: cada voto é gravado; o placar sobrevive a restart do servidor.
- **Dashboard profissional**: controle da live (iniciar/pausar/resetar/finalizar), simulador de gifts, histórico, perfil.
- **Templates**: o template demo **Lula x Bolsonaro** já vem pronto (demonstração técnica da mecânica — sem conteúdo de propaganda política).
- **Planos**: Creator (R$ 19,90/mês) e Pro (R$ 49,90/mês) — arquitetura preparada para cobrança (sem gateway nesta versão).

## 🧱 Stack

| Camada | Tecnologia |
|---|---|
| Backend | Python 3.11+ · FastAPI · SQLAlchemy 2 · SQLite (PostgreSQL-ready) · PyJWT · bcrypt |
| Tempo real | WebSocket (Starlette) + heartbeat + broadcast com limpeza de clientes mortos |
| Integração live | `TikTokLive 6.6.5` (biblioteca de terceiros — **não é API oficial do TikTok**) atrás de uma interface `LiveProvider` substituível |
| Frontend | React 18 + TypeScript + Vite (dashboard) · overlay vanilla JS sem dependências (baixo CPU no OBS) |
| Testes | pytest (42 testes) |

## 🚀 Início rápido

Requisitos: Python 3.11+, Node.js 18+.

```bash
# 1. Backend
cd backend
python -m venv venv
venv\Scripts\activate          # Windows (ou source venv/bin/activate no Linux)
pip install -r requirements.txt
copy .env.example .env         # ajuste SECRET_KEY e TIKTOK_USER
python -m app.main             # ou: uvicorn app.main:app --host 0.0.0.0 --port 8000

# 2. Frontend (desenvolvimento)
cd ../frontend
npm install
npm run dev                    # http://localhost:5173
```

Ou use os scripts prontos:

```powershell
.\scripts\start-backend.ps1
.\scripts\start-frontend.ps1
.\scripts\run-tests.ps1
```

## 🔑 Primeiro acesso

- **Dashboard:** http://localhost:5173 (dev) — ou http://localhost:8000 quando o backend serve o build de produção.
- **Conta demo:** `demo@livebattle.app` / `demo1234` (criada automaticamente no primeiro start).
- **Overlay da live:** a URL é gerada ao iniciar a live (`/overlay/{public_id}`) — aparece no dashboard com botão **COPIAR URL**.

## 🎮 Como testar a batalha demo

1. Entre no dashboard com a conta demo.
2. Abra a battle **Lula x Bolsonaro** (já vem com 10 Gift Rules).
3. Na aba **Controle da Live** → **INICIAR LIVE**.
4. Clique em **ABRIR OVERLAY** (ou copie a URL para o OBS como fonte de navegador).
5. No simulador, envie `Rose` → +5 para Lula; `Galaxy` → +750; `TikTok` → +5 para Bolsonaro.
6. O overlay atualiza na hora: placar, barra, ranking e efeitos.
7. **FINALIZAR LIVE** preserva o resultado no **Histórico**.

## 📡 Integração TikTok — honestidade total

- A conexão é feita pela biblioteca de terceiros **TikTokLive 6.6.5**, que lê o WebSocket público da live.
- **NÃO é uma API oficial do TikTok.** O TikTok pode alterar o protocolo a qualquer momento.
- O connector está isolado em `backend/app/integrations/tiktok.py` atrás da interface `LiveProvider` — substituir por outra plataforma (ou outro connector) não afeta a engine.
- Para conectar: configure seu username em **Perfil → Username TikTok** e inicie a live. Os logs (`logs/livebattle.log`) mostram `TIKTOK_CONNECTED` / `TIKTOK_DISCONNECTED` / `TIKTOK_OFFLINE`.
- **Regra de combos** (baseada nos campos reais do protocolo): só a mensagem final do envio é processada (`repeat_end == 1`); `1 gift = 1 voto`; combo de N gifts = N votos; pontos = pontos do gift × N. Deduplicação por `order_id`.

## 📁 Estrutura

```
backend/   API FastAPI, engine (eventos/regras/votos), integrações, WS, testes
frontend/  Dashboard React + TypeScript (Vite)
templates/ Templates de batalha (manifest.json + lula-x-bolsonaro)
assets/    Imagens dos templates servidas em /assets
storage/   Banco SQLite local + uploads (gitignored)
logs/      Logs da aplicação (gitignored)
docs/      ARCHITECTURE · SETUP · DEVELOPMENT · DEPLOYMENT
scripts/   start-backend · start-frontend · run-tests
```

## 📚 Documentação

- [ARCHITECTURE.md](docs/ARCHITECTURE.md) — arquitetura, fluxo de eventos, protocolo WebSocket, modelo de dados, segurança.
- [SETUP.md](docs/SETUP.md) — instalação completa e variáveis de ambiente.
- [DEVELOPMENT.md](docs/DEVELOPMENT.md) — fluxo de desenvolvimento e testes.
- [DEPLOYMENT.md](docs/DEPLOYMENT.md) — preparação para produção.

## ⚠️ Importante

- O overlay público é **somente leitura** — quem tem o link pode VER, nunca alterar.
- Rode o backend com **1 worker** (`uvicorn --workers 1`): o estado quente das lives vive no processo (cada voto é persistido e reconstruído no start).
- O template Lula x Bolsonaro é uma **demonstração técnica da mecânica**, sem propaganda ou linguagem de influência.
