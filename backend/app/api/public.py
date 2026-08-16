"""
Live Battle — Endpoints públicos do overlay (SOMENTE LEITURA).

O public_id funciona como token público: quem tem o link pode VER,
mas nunca alterar nada.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Battle, LiveSession
from ..services.live_service import build_snapshot, gift_rules_payload, manager

router = APIRouter(prefix="/api/public", tags=["public"])


@router.get("/lives/{public_id}")
def public_live_info(public_id: str, db: Session = Depends(get_db)):
    session = db.query(LiveSession).filter(LiveSession.public_id == public_id).first()
    if session is None:
        raise HTTPException(status_code=404, detail="Live não encontrada")
    battle = db.get(Battle, session.battle_id)
    snapshot = build_snapshot(session, battle, manager.get(public_id))
    snapshot["gift_rules"] = gift_rules_payload(battle)
    return snapshot
