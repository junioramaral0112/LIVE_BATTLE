"""
Live Battle — WebSocket do overlay (SOMENTE LEITURA).

- `/ws/overlay/{public_id}`: conecta, recebe snapshot imediato e atualizações.
- Heartbeat: servidor envia "ping" a cada 25s; cliente responde "pong".
  Sem resposta por 60s → conexão encerrada.
- Validação de origem (Origin) quando ALLOWED_ORIGINS configurado;
  em desenvolvimento aceita file:// (Origin null) e localhost.
- O overlay público NÃO possui nenhuma operação administrativa.
"""
import asyncio
import logging

from fastapi import WebSocket, WebSocketDisconnect

from ..config import get_settings
from ..database import SessionLocal
from ..engine.bus import bus
from ..models import Battle, LiveSession
from ..services.live_service import build_snapshot, gift_rules_payload, manager

logger = logging.getLogger("livebattle.ws")
settings = get_settings()

HEARTBEAT_SECONDS = 25
PONG_TIMEOUT_SECONDS = 60


def _origin_allowed(origin: str | None) -> bool:
    # Fontes de navegador (OBS, TikTok LIVE Studio) e file:// enviam Origin
    # ausente ou "null" — SEMPRE permitidas: o overlay é somente leitura e o
    # acesso é protegido pelo public_id (token de 32 hex aleatórios).
    if origin in (None, "", "null"):
        return True

    allowed = settings.allowed_origins_list
    if not allowed:
        # Desenvolvimento: localhost liberado
        return "localhost" in origin or "127.0.0.1" in origin
    return origin in allowed


async def overlay_endpoint(ws: WebSocket, public_id: str) -> None:
    origin = ws.headers.get("origin")
    if not _origin_allowed(origin):
        logger.warning("OVERLAY_REJECTED session=%s origin=%s", public_id, origin)
        await ws.close(code=1008, reason="Origin não permitida")
        return

    db = SessionLocal()
    try:
        session = (
            db.query(LiveSession).filter(LiveSession.public_id == public_id).first()
        )
        if session is None:
            await ws.close(code=4404, reason="Live não encontrada")
            return

        battle = db.get(Battle, session.battle_id)
        await ws.accept()
        bus.subscribe(public_id, ws)
        logger.info(
            "OVERLAY_CONNECTED session=%s total_conectados=%d",
            public_id,
            bus.subscriber_count(public_id),
        )

        # Snapshot imediato — o overlay nunca espera o próximo evento
        state = manager.get(public_id)
        snapshot = build_snapshot(session, battle, state)
        snapshot["gift_rules"] = gift_rules_payload(battle)
        await ws.send_json(snapshot)

        loop = asyncio.get_running_loop()
        last_pong = loop.time()

        async def heartbeat() -> None:
            nonlocal last_pong
            while True:
                await asyncio.sleep(HEARTBEAT_SECONDS)
                now = loop.time()
                if now - last_pong > PONG_TIMEOUT_SECONDS:
                    logger.warning(
                        "OVERLAY_TIMEOUT session=%s (sem pong por %.0fs)", public_id, now - last_pong
                    )
                    await ws.close(code=1001, reason="Timeout de heartbeat")
                    return
                try:
                    await ws.send_json({"type": "ping"})
                except Exception:  # noqa: BLE001
                    return

        hb_task = asyncio.create_task(heartbeat())

        try:
            while True:
                try:
                    message = await asyncio.wait_for(ws.receive_text(), timeout=HEARTBEAT_SECONDS + 5)
                except asyncio.TimeoutError:
                    continue
                if message == "pong":
                    last_pong = asyncio.get_event_loop().time()
                # Qualquer outra mensagem do overlay é ignorada (somente leitura)
        except WebSocketDisconnect:
            pass
        finally:
            hb_task.cancel()
            bus.unsubscribe(public_id, ws)
            logger.info(
                "OVERLAY_DISCONNECTED session=%s restantes=%d",
                public_id,
                bus.subscriber_count(public_id),
            )
    finally:
        db.close()
