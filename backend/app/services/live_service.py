"""
Live Battle — Estado quente das live sessions.

O placar ao vivo fica em memória (rápido para broadcast) e cada voto é
persistido na tabela `votes` (append-only). No startup, as sessions
ativas são reconstruídas a partir do banco — o placar sobrevive a restart.
"""
import asyncio
import logging
import uuid
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone

from sqlalchemy import delete, func
from sqlalchemy.orm import Session

from ..engine.bus import bus
from ..models import Battle, EventLog, LiveSession, Team, Vote, utcnow

logger = logging.getLogger("livebattle.live")


@dataclass
class LiveState:
    """Estado quente de uma live session (reconstruível a partir do banco)."""

    public_id: str
    battle_id: int
    user_id: int
    status: str
    started_at: datetime
    team_scores: dict[int, int] = field(default_factory=dict)
    team_votes: dict[int, int] = field(default_factory=dict)
    total_gifts: int = 0
    total_points: int = 0
    last_gift: dict | None = None
    supporters: dict[str, dict] = field(default_factory=dict)  # username → {points, gifts, avatar}
    recent_event_keys: deque[str] = field(default_factory=lambda: deque(maxlen=1000))
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)

    @property
    def top_supporters(self) -> list[dict]:
        ranked = sorted(
            self.supporters.values(), key=lambda s: (-s["points"], s["username"])
        )
        return [
            {
                "username": s["username"],
                "points": s["points"],
                "gifts": s["gifts"],
                "avatar": s.get("avatar"),
            }
            for s in ranked[:3]
        ]


class LiveStateManager:
    """Mantém o estado quente de todas as sessions ativas do processo."""

    def __init__(self) -> None:
        self._states: dict[str, LiveState] = {}

    # ── Rebuild no startup ──
    def rebuild_all(self, db: Session) -> None:
        """Reconstrói o estado das sessions ativas a partir dos votos persistidos."""
        self._states.clear()
        sessions = (
            db.query(LiveSession)
            .filter(LiveSession.status.in_(["live", "paused"]))
            .all()
        )
        for session in sessions:
            state = self._new_state(session)
            votes = (
                db.query(Vote)
                .filter(Vote.live_session_id == session.id)
                .order_by(Vote.id.asc())
                .all()
            )
            for vote in votes:
                self._apply_vote(state, vote)
            self._states[session.public_id] = state
        if sessions:
            logger.info(
                "LIVE_STATE_REBUILT sessions=%d", len(sessions)
            )

    # ── Ciclo de vida ──
    def create(self, session: LiveSession) -> LiveState:
        state = self._new_state(session)
        self._states[session.public_id] = state
        return state

    def get(self, public_id: str) -> LiveState | None:
        return self._states.get(public_id)

    def discard(self, public_id: str) -> None:
        self._states.pop(public_id, None)

    # ── Helpers ──
    @staticmethod
    def _new_state(session: LiveSession) -> LiveState:
        return LiveState(
            public_id=session.public_id,
            battle_id=session.battle_id,
            user_id=session.user_id,
            status=session.status,
            started_at=session.started_at,
        )

    @staticmethod
    def _apply_vote(state: LiveState, vote: Vote) -> None:
        state.team_scores[vote.team_id] = state.team_scores.get(vote.team_id, 0) + vote.points
        state.team_votes[vote.team_id] = state.team_votes.get(vote.team_id, 0) + vote.quantity
        state.total_gifts += vote.quantity
        state.total_points += vote.points
        supporter = state.supporters.setdefault(
            vote.username, {"username": vote.username, "points": 0, "gifts": 0, "avatar": vote.avatar_url}
        )
        supporter["points"] += vote.points
        supporter["gifts"] += vote.quantity
        if vote.avatar_url:
            supporter["avatar"] = vote.avatar_url


manager = LiveStateManager()


def new_public_id() -> str:
    return uuid.uuid4().hex  # 32 caracteres — não adivinhável


# ── Operações de sessão (persistência + estado quente) ──

def start_live(db: Session, battle: Battle, user_id: int) -> LiveSession:
    """Abre uma nova live session para a battle (uma ativa por vez)."""
    active = (
        db.query(LiveSession)
        .filter(LiveSession.battle_id == battle.id, LiveSession.status.in_(["live", "paused"]))
        .first()
    )
    if active:
        return active

    session = LiveSession(
        public_id=new_public_id(),
        battle_id=battle.id,
        user_id=user_id,
        status="live",
        started_at=utcnow(),
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    manager.create(session)
    logger.info("LIVE_STARTED battle_id=%s session=%s", battle.id, session.public_id)
    return session


def set_session_status(db: Session, public_id: str, status: str) -> LiveSession | None:
    session = db.query(LiveSession).filter(LiveSession.public_id == public_id).first()
    if session is None:
        return None
    session.status = status
    if status == "ended":
        session.ended_at = utcnow()
        state = manager.get(public_id)
        session.final_scores = dict(state.team_scores) if state else {}
        manager.discard(public_id)
        logger.info("LIVE_ENDED session=%s", public_id)
    else:
        state = manager.get(public_id)
        if state:
            state.status = status
    db.commit()
    return session


def reset_live(db: Session, public_id: str) -> LiveSession | None:
    """Zera placar e votos da session (a session continua ativa)."""
    session = db.query(LiveSession).filter(LiveSession.public_id == public_id).first()
    if session is None:
        return None
    db.execute(delete(Vote).where(Vote.live_session_id == session.id))
    db.execute(delete(EventLog).where(EventLog.live_session_id == session.id))
    db.commit()
    state = manager.get(public_id)
    if state:
        manager._states[public_id] = manager._new_state(session)
    logger.info("LIVE_RESET session=%s", public_id)
    return session


def build_snapshot(session: LiveSession, battle: Battle, state: LiveState | None) -> dict:
    """Snapshot completo enviado ao overlay ao conectar."""
    teams = sorted(battle.teams, key=lambda t: t.id)
    state = state or manager.get(session.public_id)
    # Sempre inclui TODAS as equipes (com zero quando sem votos)
    scores = {str(t.id): (state.team_scores.get(t.id, 0) if state else 0) for t in teams}
    votes = {str(t.id): (state.team_votes.get(t.id, 0) if state else 0) for t in teams}
    return {
        "type": "snapshot",
        "session": {
            "public_id": session.public_id,
            "status": session.status,
            "battle_name": battle.name,
        },
        "teams": [
            {"id": t.id, "name": t.name, "image_url": t.image_url, "color": t.color}
            for t in teams
        ],
        "scores": scores,
        "votes": votes,
        "total_gifts": state.total_gifts if state else 0,
        "total_points": state.total_points if state else 0,
        "top_supporters": state.top_supporters if state else [],
        "last_gift": state.last_gift if state else None,
    }


def gift_rules_payload(battle: Battle) -> list[dict]:
    """Regras de gifts enviadas no snapshot para o overlay exibir os valores reais."""
    team_names = {t.id: t.name for t in battle.teams}
    return [
        {
            "gift_id": rule.gift_id,
            "gift_name": rule.gift_name,
            "team": team_names.get(rule.team_id, "?"),
            "team_id": rule.team_id,
            "points": rule.points,
            "animation": rule.animation,
            "sound": rule.sound,
        }
        for rule in battle.gift_rules
        if rule.enabled
    ]


def history_summary(db: Session, public_id: str) -> dict | None:
    session = db.query(LiveSession).filter(LiveSession.public_id == public_id).first()
    if session is None:
        return None
    battle = db.get(Battle, session.battle_id)
    votes = db.query(Vote).filter(Vote.live_session_id == session.id).all()
    team_names = {t.id: t.name for t in battle.teams}
    scores: dict[str, int] = {}
    gifts = 0
    points = 0
    supporters: dict[str, dict] = {}
    for v in votes:
        name = team_names.get(v.team_id, "?")
        scores[name] = scores.get(name, 0) + v.points
        gifts += v.quantity
        points += v.points
        s = supporters.setdefault(v.username, {"username": v.username, "points": 0, "gifts": 0, "avatar": v.avatar_url})
        s["points"] += v.points
        s["gifts"] += v.quantity
    top = sorted(supporters.values(), key=lambda s: -s["points"])[:3]
    end = session.ended_at or datetime.now(timezone.utc)
    duration = max(1, int((end - session.started_at).total_seconds()))
    winner = None
    if scores and session.status == "ended":
        winner = max(scores, key=scores.get)
    return {
        "public_id": public_id,
        "battle_name": battle.name,
        "status": session.status,
        "started_at": session.started_at.isoformat(),
        "ended_at": session.ended_at.isoformat() if session.ended_at else None,
        "duration_seconds": duration,
        "total_gifts": gifts,
        "total_points": points,
        "team_scores": scores,
        "top_supporters": top,
        "gifts_per_minute": round(gifts / max(1, duration / 60), 2),
        "points_per_minute": round(points / max(1, duration / 60), 2),
        "winner_team_name": winner,
    }
