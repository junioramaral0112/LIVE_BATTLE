"""
Live Battle — Gift Rules: configurar quais presentes votam em qual equipe.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, get_owned_battle
from ..models import Battle, GiftRule, Team, User
from ..schemas import GiftRuleIn, GiftRuleOut

router = APIRouter(prefix="/api", tags=["gift-rules"])


def _validate_team(battle: Battle, team_id: int, db: Session) -> Team:
    team = db.get(Team, team_id)
    if team is None or team.battle_id != battle.id:
        raise HTTPException(status_code=400, detail="Equipe inválida para esta battle")
    return team


@router.get("/battles/{battle_id}/gift-rules", response_model=list[GiftRuleOut])
def list_rules(
    battle_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    battle = get_owned_battle(battle_id, user, db)
    return battle.gift_rules


@router.post("/battles/{battle_id}/gift-rules", response_model=GiftRuleOut, status_code=201)
def create_rule(
    battle_id: int,
    body: GiftRuleIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    battle = get_owned_battle(battle_id, user, db)
    _validate_team(battle, body.team_id, db)

    if body.gift_id is None and not (body.gift_name or "").strip():
        raise HTTPException(status_code=400, detail="Informe gift_id ou gift_name")

    rule = GiftRule(battle_id=battle.id, **body.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


@router.patch("/gift-rules/{rule_id}", response_model=GiftRuleOut)
def update_rule(
    rule_id: int,
    body: GiftRuleIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rule = db.get(GiftRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="Regra não encontrada")
    battle = get_owned_battle(rule.battle_id, user, db)
    _validate_team(battle, body.team_id, db)

    for field, value in body.model_dump().items():
        setattr(rule, field, value)
    db.commit()
    db.refresh(rule)
    return rule


@router.delete("/gift-rules/{rule_id}", status_code=204)
def delete_rule(
    rule_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    rule = db.get(GiftRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="Regra não encontrada")
    get_owned_battle(rule.battle_id, user, db)
    db.delete(rule)
    db.commit()
