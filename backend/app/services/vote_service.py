"""
Live Battle — Vote Engine: LiveEvent → regra → voto persistido → estado quente → broadcast.

Pipelines de entrada:
  1. Provider real (TikTok) → provider_manager.route_event()
  2. Simulação (endpoint do dashboard, para testes/demo) → provider_manager.inject_event()

Ambos convergem em `process_event()`, garantindo que simulação e produção
sigam exatamente o mesmo caminho de código.
"""
import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor

from sqlalchemy.orm import Session

from ..engine.bus import bus
from ..engine.events import EventType, LiveEvent
from ..engine.rules import resolve_event
from ..models import Battle, EventLog, LiveSession, Vote, utcnow
from .live_service import LiveState, manager

logger = logging.getLogger("livebattle.votes")

_db_pool = ThreadPoolExecutor(max_workers=4)


def _register_vote_sync(
    db: Session, session: LiveSession, battle: Battle, event: LiveEvent, state: LiveState
) -> dict | None:
    """Registra o voto no banco e no estado quente (executado em threadpool)."""
    action = resolve_event(event, battle.gift_rules)

    # Evento sem regra (ou não-GIFT): registra no log, sem pontuar
    if action is None:
        db.add(
            EventLog(
                live_session_id=session.id,
                event_type=event.type.value,
                order_id=event.order_id,
                payload={"gift_name": event.gift_name, "gift_id": event.gift_id},
            )
        )
        db.commit()
        return None

    vote = Vote(
        live_session_id=session.id,
        battle_id=battle.id,
        team_id=action.team_id,
        username=event.username,
        avatar_url=event.avatar_url,
        gift_id=event.gift_id,
        gift_name=event.gift_name or "",
        quantity=max(1, event.quantity),
        points=action.points,
    )
    db.add(vote)
    db.add(
        EventLog(
            live_session_id=session.id,
            event_type=EventType.GIFT.value,
            order_id=event.order_id,
            payload={
                "username": event.username,
                "gift_id": event.gift_id,
                "gift_name": event.gift_name,
                "quantity": vote.quantity,
                "points": action.points,
                "team_id": action.team_id,
            },
        )
    )
    db.commit()

    # Estado quente
    manager._apply_vote(state, vote)
    state.last_gift = {
        "username": event.username,
        "gift_name": event.gift_name,
        "quantity": vote.quantity,
        "points": action.points,
        "team_id": action.team_id,
        "avatar": event.avatar_url,
        "animation": action.animation,
        "sound": action.sound,
    }

    logger.info(
        "VOTE_REGISTERED session=%s user=%s gift=%s qty=%s points=%s team=%s",
        session.public_id,
        event.username,
        event.gift_name,
        vote.quantity,
        action.points,
        action.team_id,
    )
    teams = sorted(battle.teams, key=lambda t: t.id)
    return {
        "team_id": action.team_id,
        "team_points": state.team_scores.get(action.team_id, 0),
        "username": event.username,
        "gift_name": event.gift_name,
        "quantity": vote.quantity,
        "points": action.points,
        "animation": action.animation,
        "sound": action.sound,
        # Sempre inclui TODAS as equipes (com zero quando sem votos)
        "scores": {str(t.id): state.team_scores.get(t.id, 0) for t in teams},
        "votes": {str(t.id): state.team_votes.get(t.id, 0) for t in teams},
    }


async def process_event(db: Session, session: LiveSession, event: LiveEvent) -> None:
    """Pipeline completa de um LiveEvent: dedup → regra → persistência → broadcast."""
    state = manager.get(session.public_id)
    if state is None:
        state = manager.create(session)

    if event.type == EventType.GIFT:
        logger.info(
            "GIFT_RECEIVED session=%s user=%s gift=%s qty=%s",
            session.public_id,
            event.username,
            event.gift_name,
            event.quantity,
        )

    async with state.lock:
        if state.status not in ("live", "paused"):
            return

        # Dedup por order_id (protege contra reentrega do mesmo evento)
        if event.order_id:
            if event.order_id in state.recent_event_keys:
                logger.debug("DUPLICATE_EVENT order_id=%s ignorado", event.order_id)
                return
            state.recent_event_keys.append(event.order_id)

        loop = asyncio.get_running_loop()
        result = await loop.run_in_executor(
            _db_pool, _register_vote_sync, db, session, battle_obj(db, session), event, state
        )

    # Broadcast (fora do lock — envio é I/O)
    if event.type == EventType.GIFT and result is not None:
        await bus.broadcast(
            session.public_id,
            {
                "type": "vote",
                "team_id": result["team_id"],
                "username": result["username"],
                "gift_name": result["gift_name"],
                "quantity": result["quantity"],
                "points": result["points"],
                "animation": result["animation"],
                "sound": result["sound"],
                "team_points": result["team_points"],
                "scores": result["scores"],
                "votes": result["votes"],
                "total_gifts": state.total_gifts,
                "total_points": state.total_points,
                "top_supporters": state.top_supporters,
                "last_gift": state.last_gift,
            },
        )
    elif event.type == EventType.JOIN:
        await bus.broadcast(session.public_id, {"type": "join", "username": event.username})


def battle_obj(db: Session, session: LiveSession) -> Battle:
    return db.get(Battle, session.battle_id)  # type: ignore[return-value]
