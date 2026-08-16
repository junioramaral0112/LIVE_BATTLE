"""
Live Battle — Templates: loja/preparação e instanciação de battles a partir
de template. Os templates vivem em `templates/*/manifest.json`.
"""
import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db
from ..deps import get_current_user
from ..models import Battle, GiftRule, Team, User
from ..schemas import BattleOut, TemplateOut

router = APIRouter(prefix="/api", tags=["templates"])
settings = get_settings()


def load_templates_dir() -> list[dict]:
    """Carrega os templates definidos em templates/*/manifest.json."""
    root = Path(settings.TEMPLATES_DIR)
    templates: list[dict] = []
    if root.is_dir():
        for manifest_path in sorted(root.glob("*/manifest.json")):
            try:
                templates.append(json.loads(manifest_path.read_text(encoding="utf-8")))
            except Exception:  # noqa: BLE001 — template corrompido não pode derrubar a API
                continue
    return templates


@router.get("/templates", response_model=list[TemplateOut])
def list_templates(user: User = Depends(get_current_user)):
    return [TemplateOut.model_validate(t) for t in load_templates_dir()]


@router.post("/templates/{slug}/instantiate", response_model=BattleOut, status_code=201)
def instantiate_template(
    slug: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    manifest = next((t for t in load_templates_dir() if t.get("slug") == slug), None)
    if manifest is None:
        raise HTTPException(status_code=404, detail="Template não encontrado")

    battle = Battle(user_id=user.id, name=manifest["name"], template_slug=slug)
    db.add(battle)
    db.flush()

    teams = manifest.get("teams", [])
    if len(teams) != 2:
        raise HTTPException(status_code=400, detail="Template inválido (esperado 2 equipes)")

    created_teams = [
        Team(
            battle_id=battle.id,
            name=team["name"],
            image_url=team.get("image"),
            color=team.get("color", "#ef4444" if i == 0 else "#22c55e"),
        )
        for i, team in enumerate(teams)
    ]
    db.add_all(created_teams)
    db.flush()

    for rule in manifest.get("gift_rules", []):
        team_index = rule.get("team_index", 0)
        if team_index not in (0, 1):
            continue
        db.add(
            GiftRule(
                battle_id=battle.id,
                team_id=created_teams[team_index].id,
                gift_id=rule.get("gift_id"),
                gift_name=rule.get("gift_name"),
                points=rule.get("points", 5),
                animation=rule.get("animation"),
                sound=rule.get("sound"),
                multiplier=rule.get("multiplier", 1.0),
            )
        )

    db.commit()
    db.refresh(battle)
    return battle
