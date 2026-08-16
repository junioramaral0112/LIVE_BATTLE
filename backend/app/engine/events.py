"""
Live Battle — Event Engine: definição de eventos de live (LiveEvent).

A engine é independente de plataforma: qualquer provider (TikTok, simulador,
futuras integrações) traduz o que recebe para um `LiveEvent`.
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class EventType(str, Enum):
    GIFT = "GIFT"
    LIKE = "LIKE"
    FOLLOW = "FOLLOW"
    JOIN = "JOIN"
    SHARE = "SHARE"
    COMMENT = "COMMENT"


@dataclass
class LiveEvent:
    """Evento normalizado de uma live — o contrato entre provider e engine."""

    type: EventType
    username: str
    # GIFT
    gift_id: int | None = None
    gift_name: str | None = None
    quantity: int = 1
    # Comum
    avatar_url: str | None = None
    # Identificador único da mensagem na plataforma (para deduplicação)
    order_id: str | None = None
    # Dados adicionais específicos do evento (LIKE count, COMMENT text, etc.)
    extra: dict[str, Any] = field(default_factory=dict)
