"""
Testes da Rule Engine: gift → lado correto, pontos, prioridade de match e combos.
"""
from app.engine.events import EventType, LiveEvent
from app.engine.rules import match_gift_rule, normalize_name, resolve_event
from app.models import GiftRule


def _rule(team_id=1, gift_id=None, gift_name=None, points=5, enabled=True, multiplier=1.0):
    return GiftRule(
        id=1,
        battle_id=1,
        team_id=team_id,
        gift_id=gift_id,
        gift_name=gift_name,
        points=points,
        enabled=enabled,
        multiplier=multiplier,
    )


# ── TESTE 1: Gift → lado correto ──
def test_match_by_exact_name_case_insensitive():
    rules = [
        _rule(team_id=1, gift_name="Rose"),
        _rule(team_id=2, gift_name="Galaxy"),
    ]
    event = LiveEvent(type=EventType.GIFT, username="u", gift_name="ROSE")
    match = match_gift_rule(event, rules)
    assert match is not None and match.rule.team_id == 1
    assert match.via == "name_exact"


def test_match_by_gift_id_has_priority_over_name():
    # O mesmo gift tem regra por id (equipe 2) e por nome (equipe 1):
    # a regra por gift_id deve vencer.
    rules = [
        _rule(team_id=1, gift_name="Rose"),
        _rule(team_id=2, gift_id=5655, gift_name="Rose"),
    ]
    event = LiveEvent(type=EventType.GIFT, username="u", gift_id=5655, gift_name="Rose")
    match = match_gift_rule(event, rules)
    assert match is not None and match.rule.team_id == 2
    assert match.via == "gift_id"


def test_match_by_normalized_name_fallback():
    # "Boxing  Gloves" (espaços extras) deve casar com "Boxing gloves" por normalização
    rules = [_rule(team_id=1, gift_name="Boxing gloves", points=250)]
    event = LiveEvent(type=EventType.GIFT, username="u", gift_name="  Boxing   Gloves ")
    match = match_gift_rule(event, rules)
    assert match is not None and match.rule.team_id == 1
    assert match.via == "name_normalized"


def test_disabled_rule_is_ignored():
    rules = [_rule(team_id=1, gift_name="Rose", enabled=False)]
    assert match_gift_rule(LiveEvent(type=EventType.GIFT, username="u", gift_name="Rose"), rules) is None


def test_no_rule_returns_none():
    rules = [_rule(team_id=1, gift_name="Galaxy")]
    assert match_gift_rule(LiveEvent(type=EventType.GIFT, username="u", gift_name="Rose"), rules) is None


def test_substring_does_not_match():
    # "rose" dentro de outro nome NÃO pode casar (proibido substring)
    rules = [_rule(team_id=1, gift_name="Rose")]
    event = LiveEvent(type=EventType.GIFT, username="u", gift_name="Wild Rose Bouquet")
    assert match_gift_rule(event, rules) is None


# ── TESTE 2: Gift → quantidade correta de pontos ──
def test_points_simple():
    rules = [_rule(team_id=1, gift_name="Rose", points=5)]
    action = resolve_event(LiveEvent(type=EventType.GIFT, username="u", gift_name="Rose"), rules)
    assert action is not None and action.points == 5


def test_points_with_multiplier():
    rules = [_rule(team_id=1, gift_name="Rose", points=5, multiplier=2.0)]
    action = resolve_event(LiveEvent(type=EventType.GIFT, username="u", gift_name="Rose"), rules)
    assert action is not None and action.points == 10


# ── TESTE 9: Combo / repeat_count conforme a regra definida ──
def test_combo_quantity_multiplies_points():
    # Regra documentada: 1 gift = 1 voto; combo de N = N votos; pontos × N.
    rules = [_rule(team_id=1, gift_name="Rose", points=5)]
    event = LiveEvent(type=EventType.GIFT, username="u", gift_name="Rose", quantity=10)
    action = resolve_event(event, rules)
    assert action is not None and action.points == 50


def test_quantity_never_zero_or_negative():
    rules = [_rule(team_id=1, gift_name="Rose", points=5)]
    action = resolve_event(LiveEvent(type=EventType.GIFT, username="u", gift_name="Rose", quantity=0), rules)
    assert action is not None and action.points == 5


def test_normalize_name():
    assert normalize_name("  Bóxing  Gloves! ") == "boxinggloves"
    assert normalize_name(None) == ""
    assert normalize_name("") == ""


def test_non_gift_events_do_not_score():
    # LIKE/FOLLOW/JOIN/SHARE/COMMENT: preparados, sem pontuação nesta versão
    rules = [_rule(team_id=1, gift_name="Rose")]
    for etype in (EventType.LIKE, EventType.FOLLOW, EventType.JOIN, EventType.SHARE, EventType.COMMENT):
        assert resolve_event(LiveEvent(type=etype, username="u", gift_name="Rose"), rules) is None
