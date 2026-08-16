"""
Live Battle — Schemas Pydantic (validação de entrada e formato de resposta).
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ── Auth ──
class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    name: str
    plan: str
    tiktok_username: str | None = None
    avatar_url: str | None = None
    created_at: datetime


class TokenOut(BaseModel):
    token: str
    user: UserOut


class ProfileIn(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    tiktok_username: str | None = Field(default=None, max_length=80)
    avatar_url: str | None = None


# ── Battles / Teams ──
class TeamIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    image_url: str | None = None
    color: str | None = Field(default=None, max_length=9)


class BattleCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    team_a: TeamIn
    team_b: TeamIn


class BattleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    status: str
    template_slug: str | None = None
    created_at: datetime
    teams: list["TeamOut"] = []
    gift_rules: list["GiftRuleOut"] = []


class TeamOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    image_url: str | None = None
    color: str | None = None


# ── Gift Rules ──
class GiftRuleIn(BaseModel):
    team_id: int
    points: int = Field(ge=0, le=10_000_000)
    gift_id: int | None = Field(default=None, ge=0)
    gift_name: str | None = Field(default=None, max_length=160)
    enabled: bool = True
    animation: str | None = Field(default=None, max_length=40)
    sound: str | None = Field(default=None, max_length=40)
    multiplier: float = Field(default=1.0, ge=0.0, le=100.0)


class GiftRuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    battle_id: int
    team_id: int
    gift_id: int | None = None
    gift_name: str | None = None
    points: int
    enabled: bool
    animation: str | None = None
    sound: str | None = None
    multiplier: float


# ── Live sessions ──
class LiveSessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    public_id: str
    battle_id: int
    status: str
    started_at: datetime
    ended_at: datetime | None = None
    final_scores: dict | None = None


class SimulateIn(BaseModel):
    gift_name: str | None = Field(default=None, max_length=160)
    gift_id: int | None = Field(default=None, ge=0)
    username: str = Field(default="demo_viewer", max_length=120)
    quantity: int = Field(default=1, ge=1, le=100_000)


class HistorySummaryOut(BaseModel):
    public_id: str
    battle_name: str
    status: str
    started_at: datetime
    ended_at: datetime | None = None
    duration_seconds: int | None = None
    total_gifts: int
    total_points: int
    team_scores: dict
    top_supporters: list[dict]
    gifts_per_minute: float
    points_per_minute: float
    winner_team_name: str | None = None


# ── Templates ──
class TemplateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    name: str
    description: str
    category: str
