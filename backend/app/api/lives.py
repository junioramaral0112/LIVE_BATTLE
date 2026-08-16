"""
Live Battle — Controle da live: iniciar, pausar, resetar, finalizar,
simular eventos e consultar histórico.

Somente o DONO da battle (dashboard autenticado) opera o controle.
O overlay público nunca acessa estas rotas.
"""
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, get_owned_battle
from ..engine.bus import bus
from ..engine.events import EventType, LiveEvent
from ..integrations.manager import provider_manager
from ..models import Battle, LiveSession, User
from ..schemas import SimulateIn
from ..services.live_service import (
    build_snapshot,
    history_summary,
    manager,
    reset_live,
    set_session_status,
    start_live,
)

logger = logging.getLogger("livebattle.lives")
router = APIRouter(prefix="/api", tags=["lives"])


def _get_session(public_id: str, user: User, db: Session) -> LiveSession:
    session = db.query(LiveSession).filter(LiveSession.public_id == public_id).first()
    if session is None or session.user_id != user.id:
        raise HTTPException(status_code=404, detail="Live não encontrada")
    return session


@router.post("/battles/{battle_id}/live/start")
async def start(
    battle_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    battle = get_owned_battle(battle_id, user, db)
    if len(battle.teams) < 2:
        raise HTTPException(status_code=400, detail="A battle precisa de 2 equipes")

    session = start_live(db, battle, user.id)

    # Garante a conexão TikTok do streamer (se configurada no perfil)
    if user.tiktok_username:
        await provider_manager.ensure_for_user(user)

    return {"public_id": session.public_id, "status": session.status}


@router.get("/lives/{public_id}")
def live_status(
    public_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    session = _get_session(public_id, user, db)
    battle = db.get(Battle, session.battle_id)
    return build_snapshot(session, battle, manager.get(public_id))


@router.post("/lives/{public_id}/pause")
async def pause(
    public_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    session = _get_session(public_id, user, db)
    if session.status != "live":
        raise HTTPException(status_code=400, detail="A live não está ao vivo")
    set_session_status(db, public_id, "paused")
    await bus.broadcast(public_id, {"type": "status", "status": "paused"})
    return {"status": "paused"}


@router.post("/lives/{public_id}/resume")
async def resume(
    public_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    session = _get_session(public_id, user, db)
    if session.status != "paused":
        raise HTTPException(status_code=400, detail="A live não está pausada")
    set_session_status(db, public_id, "live")
    await bus.broadcast(public_id, {"type": "status", "status": "live"})
    return {"status": "live"}


@router.post("/lives/{public_id}/reset")
async def reset(
    public_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """Zera o placar da live (com confirmação no dashboard)."""
    session = _get_session(public_id, user, db)
    reset_live(db, public_id)
    battle = db.get(Battle, session.battle_id)
    snapshot = build_snapshot(session, battle, manager.get(public_id))
    await bus.broadcast(public_id, {"type": "reset", **snapshot})
    return {"status": "reset"}


@router.post("/lives/{public_id}/finish")
async def finish(
    public_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """Finaliza a live — preserva o histórico para consulta posterior."""
    session = _get_session(public_id, user, db)
    if session.status == "ended":
        raise HTTPException(status_code=400, detail="A live já foi finalizada")
    set_session_status(db, public_id, "ended")
    await bus.broadcast(public_id, {"type": "status", "status": "ended"})
    return {"status": "ended"}


@router.post("/lives/{public_id}/simulate")
async def simulate(
    public_id: str,
    body: SimulateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Simula um gift — mesmo pipeline dos eventos reais (para testes e demo)."""
    session = _get_session(public_id, user, db)
    if session.status not in ("live", "paused"):
        raise HTTPException(status_code=400, detail="A live não está ativa")

    event = LiveEvent(
        type=EventType.GIFT,
        username=body.username,
        gift_id=body.gift_id,
        gift_name=body.gift_name,
        quantity=body.quantity,
        order_id=None,
    )
    await provider_manager.inject_event(session, event)

    battle = db.get(Battle, session.battle_id)
    state = manager.get(public_id)
    return build_snapshot(session, battle, state)


# ── Histórico ──
@router.get("/history")
def history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sessions = (
        db.query(LiveSession)
        .filter(LiveSession.user_id == user.id)
        .order_by(LiveSession.started_at.desc())
        .all()
    )
    return [history_summary(db, s.public_id) for s in sessions]


@router.get("/history/{public_id}")
def history_detail(
    public_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    session = db.query(LiveSession).filter(LiveSession.public_id == public_id).first()
    if session is None or session.user_id != user.id:
        raise HTTPException(status_code=404, detail="Live não encontrada")
    summary = history_summary(db, public_id)
    if summary is None:
        raise HTTPException(status_code=404, detail="Live não encontrada")
    return summary
