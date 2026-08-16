# Live Battle — Arquitetura

## Visão

```
ESPECTADOR (TikTok)
      │  envia gift na live
      ▼
TIKTOK LIVE (WebSocket público)
      │  TikTokLive 6.6.5 (biblioteca de terceiros, NÃO oficial)
      ▼
TikTokProvider (integrations/tiktok.py)
      │  traduz para LiveEvent (tipo, username, gift_id, gift_name, quantity, order_id)
      ▼
ProviderManager (integrations/manager.py)
      │  roteia para as LiveSessions ativas do streamer
      ▼
Vote Engine (services/vote_service.py)
      │  1. dedup por order_id
      │  2. Rule Engine resolve o gift → equipe + pontos (×multiplier ×quantity)
      │  3. voto persistido (tabela votes, append-only)
      │  4. estado quente atualizado (LiveState em memória)
      │  5. EventLog registrado
      ▼
SessionBus (engine/bus.py)
      │  broadcast p/ overlays do canal (limpa clientes mortos)
      ▼
OVERLAY (somente leitura) — /overlay/{public_id} → /ws/overlay/{public_id}
```

O **simulador** do dashboard (POST `/api/lives/{public_id}/simulate`) injeta o `LiveEvent`
no mesmo pipeline — simulação e produção seguem exatamente o mesmo caminho de código.

## Camadas do backend

| Módulo | Responsabilidade |
|---|---|
| `app/config.py` | Config via `.env` (pydantic-settings) + planos Creator/Pro |
| `app/database.py` | SQLAlchemy 2 (SQLite dev / PostgreSQL-ready), WAL + busy timeout |
| `app/models.py` | User, Battle, Team, GiftRule, LiveSession, Vote, EventLog, Template |
| `app/security.py` | bcrypt + JWT (HS256) |
| `app/engine/events.py` | `LiveEvent` — contrato normalizado (GIFT, LIKE, FOLLOW, JOIN, SHARE, COMMENT) |
| `app/engine/rules.py` | Rule Engine: gift_id → nome exato → nome normalizado (nunca substring) |
| `app/engine/bus.py` | Broadcast por sessão com `gather(return_exceptions)` e remoção de clientes mortos |
| `app/services/live_service.py` | LiveStateManager (estado quente, rebuild no startup), snapshot, histórico |
| `app/services/vote_service.py` | Pipeline do voto: dedup → regra → persistência → broadcast |
| `app/integrations/base.py` | `LiveProvider` (interface substituível) |
| `app/integrations/tiktok.py` | TikTokProvider: supervisor com reconexão (backoff 5→60s), combos, dedup |
| `app/integrations/manager.py` | ProviderManager: conexões por streamer + roteamento de eventos |
| `app/websocket/overlay.py` | WS overlay: snapshot, heartbeat 25s/pong 60s, validação de origem |
| `app/api/` | REST: auth, battles, gift-rules, lives, history, profile, templates, public |

## Modelo de dados

```
users ─┬─ battles ──┬─ teams ──── gift_rules (gift_id/gift_name, pontos, equipe, efeitos)
       │            ├─ live_sessions (public_id, status live|paused|ended, final_scores)
       │            └─ votes (username, gift, quantity, pontos, equipe, timestamp)
       └─ ...
event_logs: log de eventos por sessão (dedup por order_id)
templates: loja de templates (manifest JSON)
```

## Estado quente × persistência

- **Em memória**: `LiveState` por sessão ativa (placar, ranking, último gift, dedup recente) — rápido para broadcast.
- **Persistente**: cada `Vote` gravado na hora (append-only). No startup, `rebuild_all()` reconstrói o estado quente das sessões ativas → **restart não zera o placar**.
- Importante: rodar com **1 worker** (o estado quente é por processo; com N workers cada um teria uma cópia).

## Protocolo WebSocket do overlay

| Mensagem (servidor → overlay) | Quando |
|---|---|
| `{"type":"snapshot", "session", "teams", "scores", "votes", "top_supporters", "gift_rules", "last_gift", ...}` | Ao conectar e em reset |
| `{"type":"vote", "team_id", "username", "gift_name", "quantity", "points", "scores", "votes", "top_supporters", "last_gift", ...}` | A cada voto |
| `{"type":"join", "username"}` | Entrada na live |
| `{"type":"status", "status"}` | Pause/resume/finish |
| `{"type":"ping"}` | Heartbeat (a cada 25s; overlay responde `"pong"`) |

Overlay → servidor: apenas `"pong"`. **Nenhuma operação administrativa existe no WS.**

## Segurança

- **Dashboard**: JWT Bearer em todas as rotas admin (battles, rules, lives, history, profile).
- **Overlay**: `public_id` (32 hex aleatórios) = token público de LEITURA. Validação de `Origin` quando `ALLOWED_ORIGINS` configurado; em dev aceita `file://` e localhost.
- **Isolamento**: toda operação verifica `battle.user_id == user.id` (404 para não vazar existência).
- **Uploads**: extensões de imagem permitidas + limite de 5 MB, nomes gerados (UUID).
- **Sem segredos no código**: tudo via `.env` (exemplo em `.env.example`, o real no `.gitignore`).

## Regra de combos (documentada)

Baseada nos campos reais entregues pelo TikTokLive 6.6.5 (`WebcastGiftMessage`):
- `repeat_end == 1` → mensagem FINAL do envio (gift único chega com `repeat_end=1`).
- Mensagens intermediárias (`repeat_end != 1`) são ignoradas.
- `quantity = max(1, repeat_count)`; `pontos = pontos_do_gift × multiplier × quantity`.
- Dedup: `order_id` guardado em deque por sessão.
- **1 gift = 1 voto; combo de N = N votos.**

## Preparação para o futuro

- `LiveProvider` permite novos connectors (YouTube/Twitch/Kick) sem tocar na engine.
- `EventType` (GIFT/LIKE/FOLLOW/JOIN/SHARE/COMMENT) já modelado para novas regras de pontuação.
- Tabela `templates` + `templates/*/manifest.json` prepara a Template Store.
- `users.plan` + `PLANS` prepara cobrança (sem gateway nesta versão).
- `EventLog` + agregações do histórico preparam analytics (gifts/min, pontos/min, top supporters).
