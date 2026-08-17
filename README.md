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
- **Overlay** (somente leitura): visual original **Battle Pro** preservado — fotos dos candidatos em destaque, placares sobrepostos, grade de gifts com ícones, pódio com coroa 👑, explosão dourada, som tuturu e narração por voz — agora sobre o motor novo (valores reais das Gift Rules, snapshot ao conectar, indicador 🟢 LIVE / 🟠 RECONNECTING e reconexão automática).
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

# 2. Frontend (uma vez)
cd ../frontend
npm install
npm run build                  # gera dist/ — o backend serve o dashboard
```

Ou use os scripts prontos:

```powershell
.\scripts\start-backend.ps1    # sobe TUDO em http://localhost:8000 (produção local)
.\scripts\start-frontend.ps1   # dashboard em dev (http://localhost:5173)
.\scripts\run-tests.ps1
```

## ▶️ Forma única de execução

| Modo | Como rodar | URLs |
|---|---|---|
| **Produção local (recomendado)** | Só o backend: `.\scripts\start-backend.ps1` (ou `python -m app.main`) | **Tudo em `http://localhost:8000`** — dashboard, API, overlay e imagens |
| **Desenvolvimento** | Backend em :8000 **+** frontend dev em :5173 (`.\scripts\start-frontend.ps1`) | Dashboard: http://localhost:5173 · API/overlay: http://localhost:8000 |

> Em produção local, abra **somente** `http://localhost:8000` — o backend serve o
> dashboard buildado (`frontend/dist`), os assets JS/CSS em `/static`, as imagens
> em `/assets` e o overlay em `/overlay/{public_id}`.

## 🔑 Primeiro acesso

- **Dashboard:** http://localhost:5173 (dev) — ou http://localhost:8000 quando o backend serve o build de produção.
- **Conta demo:** `demo@livebattle.app` / `demo1234` (criada automaticamente no primeiro start).
- **Overlay da live:** a URL é gerada ao iniciar a live (`/overlay/{public_id}`) — aparece no dashboard com botão **COPIAR URL**.

## 🎮 Como testar a batalha demo

1. Entre no dashboard com a conta demo.
2. Abra a battle **Lula x Bolsonaro** (já vem com 10 Gift Rules).
3. Na aba **Controle da Live** → **INICIAR LIVE**.
4. Clique em **ABRIR OVERLAY** (ou copie a URL para o OBS/LIVE Studio como fonte de navegador).
5. No simulador, envie `Rose` → +5 para Lula; `Galaxy` → +750; `TikTok` → +5 para Bolsonaro.
6. O overlay atualiza na hora: placar, barra, ranking e efeitos.
7. **FINALIZAR LIVE** preserva o resultado no **Histórico**.

## 📺 COMO USAR NO TIKTOK LIVE STUDIO

1. **Inicie o Live Battle** — `.\scripts\start-backend.ps1` e entre no dashboard.
2. **Inicie a LIVE** — Dashboard → sua battle → aba **Controle da Live** → **INICIAR LIVE**.
3. **Copie a URL do overlay** — clique em **COPIAR URL** (formato: `http://localhost:8000/overlay/{public_id}`).
4. **Adicione a fonte** — no LIVE Studio, adicione uma fonte **Navegador/Página Web** (quando o ambiente suportar fontes web) e cole a URL.
5. **Configure a resolução** — 1920×1080 (16:9); o overlay se adapta ao tamanho da fonte.
6. **Posicione o overlay** — arrange a fonte na cena (canto superior ou inferior, conforme seu layout).
7. **Inicie a transmissão** — o overlay mostra 🟢 LIVE quando conectado; se cair, reconecta sozinho.

### OBS Studio (Browser Source)

1. Fontes → **+** → **Navegador**.
2. URL: a mesma do overlay. Resolução: 1920×1080, FPS 30.
3. Em cenas ao vivo com fundo transparente, use `?bg=transparent` no fim da URL.
4. Teste antes: envie um gift no **simulador** do dashboard e confirme o placar no OBS.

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
