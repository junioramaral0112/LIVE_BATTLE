"""
Live Battle — Modelos de dados (SQLAlchemy 2.0).

Entidades: User, Battle, Team, GiftRule, LiveSession, Vote, EventLog, Template.
"""
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))
    plan: Mapped[str] = mapped_column(String(20), default="creator")  # creator | pro
    tiktok_username: Mapped[str | None] = mapped_column(String(80), nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    battles: Mapped[list["Battle"]] = relationship(back_populates="owner", cascade="all, delete-orphan")


class Battle(Base):
    __tablename__ = "battles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(20), default="draft")  # draft | ready
    template_slug: Mapped[str | None] = mapped_column(String(80), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    owner: Mapped["User"] = relationship(back_populates="battles")
    teams: Mapped[list["Team"]] = relationship(
        back_populates="battle", cascade="all, delete-orphan", order_by="Team.id"
    )
    gift_rules: Mapped[list["GiftRule"]] = relationship(
        back_populates="battle", cascade="all, delete-orphan"
    )
    live_sessions: Mapped[list["LiveSession"]] = relationship(back_populates="battle")


class Team(Base):
    __tablename__ = "teams"

    id: Mapped[int] = mapped_column(primary_key=True)
    battle_id: Mapped[int] = mapped_column(ForeignKey("battles.id"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    image_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    color: Mapped[str] = mapped_column(String(9), default="#ef4444")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    battle: Mapped["Battle"] = relationship(back_populates="teams")
    gift_rules: Mapped[list["GiftRule"]] = relationship(back_populates="team", cascade="all, delete-orphan")


class GiftRule(Base):
    __tablename__ = "gift_rules"

    id: Mapped[int] = mapped_column(primary_key=True)
    battle_id: Mapped[int] = mapped_column(ForeignKey("battles.id"), index=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"))
    # Prioridade de match: gift_id → nome exato → nome normalizado (fallback controlado)
    gift_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    gift_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    points: Mapped[int] = mapped_column(Integer, default=5)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    animation: Mapped[str | None] = mapped_column(String(40), nullable=True)  # explosion | glow | ...
    sound: Mapped[str | None] = mapped_column(String(40), nullable=True)
    multiplier: Mapped[float] = mapped_column(Float, default=1.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    battle: Mapped["Battle"] = relationship(back_populates="gift_rules")
    team: Mapped["Team"] = relationship(back_populates="gift_rules")


class LiveSession(Base):
    __tablename__ = "live_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    public_id: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    battle_id: Mapped[int] = mapped_column(ForeignKey("battles.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), default="live")  # live | paused | ended
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    final_scores: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    battle: Mapped["Battle"] = relationship(back_populates="live_sessions")
    votes: Mapped[list["Vote"]] = relationship(back_populates="session", cascade="all, delete-orphan")


class Vote(Base):
    __tablename__ = "votes"

    id: Mapped[int] = mapped_column(primary_key=True)
    live_session_id: Mapped[int] = mapped_column(ForeignKey("live_sessions.id"), index=True)
    battle_id: Mapped[int] = mapped_column(ForeignKey("battles.id"))
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"))
    username: Mapped[str] = mapped_column(String(120))
    avatar_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    gift_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    gift_name: Mapped[str] = mapped_column(String(160))
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    points: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)

    session: Mapped["LiveSession"] = relationship(back_populates="votes")


class EventLog(Base):
    __tablename__ = "event_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    live_session_id: Mapped[int] = mapped_column(ForeignKey("live_sessions.id"), index=True)
    event_type: Mapped[str] = mapped_column(String(40))  # GIFT | LIKE | FOLLOW | JOIN | SHARE | COMMENT
    order_id: Mapped[str | None] = mapped_column(String(120), nullable=True)  # dedup
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Template(Base):
    __tablename__ = "templates"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str] = mapped_column(String(40), default="battle")
    manifest: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
