"""
Live Battle — Rule Engine: transforma LiveEvent em Ação (equipe + pontos + efeitos).

Prioridade de match da GiftRule (conforme especificação):
  1. gift_id (identificador confiável da plataforma)
  2. nome exato do gift (case-insensitive)
  3. nome normalizado como fallback controlado (lowercase, sem acentos/espaços)
"""
import re
import unicodedata
from dataclasses import dataclass, field

from ..models import GiftRule
from .events import EventType, LiveEvent


def normalize_name(name: str | None) -> str:
    """Normaliza um nome para comparação tolerante: lowercase, sem acentos, sem símbolos."""
    if not name:
        return ""
    text = unicodedata.normalize("NFKD", name.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "", text)


@dataclass
class ResolvedAction:
    """Resultado da avaliação de um evento contra as regras."""

    team_id: int
    points: int
    animation: str | None = None
    sound: str | None = None
    rule_id: int | None = None

    @property
    def effects(self) -> dict:
        return {
            "animation": self.animation,
            "sound": self.sound,
        }


@dataclass
class RuleMatch:
    rule: GiftRule
    via: str  # "gift_id" | "name_exact" | "name_normalized"


def match_gift_rule(event: LiveEvent, rules: list[GiftRule]) -> RuleMatch | None:
    """
    Encontra a primeira regra ativa que casa com o gift do evento.

    Nunca usa substring — apenas id, nome exato ou nome normalizado.
    """
    enabled = [r for r in rules if r.enabled]

    # 1) gift_id — prioridade máxima (identificador confiável da plataforma)
    if event.gift_id is not None:
        for rule in enabled:
            if rule.gift_id is not None and rule.gift_id == event.gift_id:
                return RuleMatch(rule=rule, via="gift_id")

    # 2) nome exato (case-insensitive)
    raw_name = (event.gift_name or "").strip().lower()
    if raw_name:
        for rule in enabled:
            if rule.gift_name and rule.gift_name.strip().lower() == raw_name:
                return RuleMatch(rule=rule, via="name_exact")

    # 3) fallback controlado: nome normalizado (sem acentos, sem espaços, lowercase)
    norm_name = normalize_name(event.gift_name)
    if norm_name:
        for rule in enabled:
            if rule.gift_name and normalize_name(rule.gift_name) == norm_name:
                return RuleMatch(rule=rule, via="name_normalized")

    return None


def resolve_event(event: LiveEvent, rules: list[GiftRule]) -> ResolvedAction | None:
    """
    Avalia um evento contra as regras e devolve a ação resultante.

    Regra de combos (documentada): o provider só emite GIFT quando o envio
    termina (repeat_end=1), trazendo quantity = nº de gifts do combo.
    Pontos finais = points × multiplier × quantity.
    """
    if event.type != EventType.GIFT:
        # LIKE/FOLLOW/JOIN/SHARE/COMMENT: preparados na arquitetura,
        # ainda sem regras de pontuação nesta versão.
        return None

    match = match_gift_rule(event, rules)
    if match is None:
        return None

    quantity = max(1, event.quantity)
    points = int(match.rule.points * match.rule.multiplier * quantity)

    return ResolvedAction(
        team_id=match.rule.team_id,
        points=points,
        animation=match.rule.animation,
        sound=match.rule.sound,
        rule_id=match.rule.id,
    )
