"""
Testes do WebSocket do overlay: snapshot, atualizações, heartbeat,
desconexão, reconexão e validação de origem.
"""
import time

from app.config import get_settings
from app.engine.bus import bus
from app.websocket import overlay as overlay_mod
from helpers import simulate


# ── TESTE 5 (WS): Snapshot imediato ao conectar ──
def test_overlay_receives_snapshot_on_connect(client, demo_headers, demo_battle, live_public_id):
    with client.websocket_connect(f"/ws/overlay/{live_public_id}") as ws:
        data = ws.receive_json()
        assert data["type"] == "snapshot"
        assert data["session"]["public_id"] == live_public_id
        assert data["session"]["battle_name"] == "Lula x Bolsonaro"
        assert len(data["teams"]) == 2
        assert len(data["gift_rules"]) == 10


def test_overlay_receives_vote_update(client, demo_headers, demo_battle, live_public_id):
    with client.websocket_connect(f"/ws/overlay/{live_public_id}") as ws:
        ws.receive_json()  # snapshot
        res = simulate(client, demo_headers, live_public_id, "Rose", username="joao")
        assert res.status_code == 200
        msg = ws.receive_json()
        assert msg["type"] == "vote"
        assert msg["username"] == "joao"
        assert msg["points"] == 5


def test_overlay_receives_join(client, demo_headers, demo_battle, live_public_id):
    from app.database import SessionLocal
    from app.engine.events import EventType, LiveEvent
    from app.integrations.manager import provider_manager
    from app.models import LiveSession

    with SessionLocal() as db:
        session = db.query(LiveSession).filter(LiveSession.public_id == live_public_id).first()

    with client.websocket_connect(f"/ws/overlay/{live_public_id}") as ws:
        ws.receive_json()  # snapshot
        # Executa a injeção dentro do loop da aplicação (portal do TestClient)
        client.portal.call(
            provider_manager.inject_event,
            session,
            LiveEvent(type=EventType.JOIN, username="visitante"),
        )
        msg = ws.receive_json()
        assert msg["type"] == "join"
        assert msg["username"] == "visitante"


# ── TESTE 6: Cliente desconectado é removido e não quebra o broadcast ──
def test_disconnect_removes_subscriber(client, demo_headers, demo_battle, live_public_id):
    with client.websocket_connect(f"/ws/overlay/{live_public_id}") as ws:
        ws.receive_json()
        assert bus.subscriber_count(live_public_id) == 1

    # Após o contexto sair, o handler deve ter removido o cliente
    deadline = time.time() + 2
    while bus.subscriber_count(live_public_id) > 0 and time.time() < deadline:
        time.sleep(0.05)
    assert bus.subscriber_count(live_public_id) == 0

    # E o broadcast continua funcionando para zero clientes (sem exceção)
    res = simulate(client, demo_headers, live_public_id, "Rose")
    assert res.status_code == 200


# ── TESTE 7: Reconexão recebe snapshot com o estado atual ──
def test_reconnect_receives_current_state(client, demo_headers, demo_battle, live_public_id):
    simulate(client, demo_headers, live_public_id, "Rose", username="a")

    with client.websocket_connect(f"/ws/overlay/{live_public_id}") as ws:
        first = ws.receive_json()
        assert first["type"] == "snapshot"
        assert first["total_points"] == 5

    # Desconectou. Novo voto. Reconecta → snapshot deve refletir o voto novo.
    simulate(client, demo_headers, live_public_id, "Capybara", username="b")

    with client.websocket_connect(f"/ws/overlay/{live_public_id}") as ws:
        second = ws.receive_json()
        assert second["type"] == "snapshot"
        assert second["total_points"] == 55


# ── Heartbeat: servidor envia ping e aceita pong ──
def test_heartbeat_ping(client, live_public_id, monkeypatch):
    monkeypatch.setattr(overlay_mod, "HEARTBEAT_SECONDS", 0.3)
    with client.websocket_connect(f"/ws/overlay/{live_public_id}") as ws:
        ws.receive_json()  # snapshot
        ping = ws.receive_json()
        assert ping["type"] == "ping"
        ws.send_text("pong")


# ── Validação de origem ──
def test_null_origin_allowed_even_with_strict_list(client, live_public_id, monkeypatch):
    """OBS/TikTok LIVE Studio enviam Origin null/ausente — SEMPRE permitido (overlay é somente leitura)."""
    settings = get_settings()
    monkeypatch.setattr(settings, "ALLOWED_ORIGINS", "https://dashboard.legitimo.com")

    with client.websocket_connect(
        f"/ws/overlay/{live_public_id}", headers={"origin": "null"}
    ) as ws:
        data = ws.receive_json()
        assert data["type"] == "snapshot"


def test_origin_rejected_when_not_allowed(client, live_public_id, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "ALLOWED_ORIGINS", "https://dashboard.legitimo.com")

    rejected = False
    from starlette.testclient import WebSocketDenialResponse
    from starlette.websockets import WebSocketDisconnect

    try:
        with client.websocket_connect(
            f"/ws/overlay/{live_public_id}", headers={"origin": "https://site-malicioso.com"}
        ) as ws:
            ws.receive_json()
    except WebSocketDenialResponse:
        rejected = True
    except WebSocketDisconnect:
        rejected = True
    assert rejected, "Conexão com origem não permitida deveria ter sido recusada"


def test_unknown_public_id_closed(client):
    from starlette.testclient import WebSocketDenialResponse
    from starlette.websockets import WebSocketDisconnect

    try:
        with client.websocket_connect("/ws/overlay/naoexiste000000000000000000000000") as ws:
            ws.receive_json()
        raise AssertionError("Deveria ter sido recusado")
    except (WebSocketDenialResponse, WebSocketDisconnect):
        pass
