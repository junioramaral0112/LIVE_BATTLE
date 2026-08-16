"""
Live Battle — Seed de dados demo (idempotente).

Cria no primeiro start:
  - usuário demo (e-mail/senha em .env);
  - template "Lula x Bolsonaro" já instanciado para o usuário demo,
    com equipes, imagens e Gift Rules iniciais.

O template é uma DEMONSTRAÇÃO TÉCNICA da mecânica presente → pontos → equipe.
Sem conteúdo de propaganda política.
"""
import json
import logging
from pathlib import Path

from sqlalchemy.orm import Session

from .config import get_settings
from .models import Battle, GiftRule, Team, User
from .security import hash_password

logger = logging.getLogger("livebattle.seed")
settings = get_settings()


def _load_manifest(slug: str) -> dict:
    manifest_path = Path(settings.TEMPLATES_DIR) / slug / "manifest.json"
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def seed(db: Session) -> None:
    # ── Usuário demo ──
    demo = db.query(User).filter(User.email == settings.DEMO_EMAIL.lower()).first()
    if demo is None:
        demo = User(
            email=settings.DEMO_EMAIL.lower(),
            name="Junior",
            password_hash=hash_password(settings.DEMO_PASSWORD),
            plan="pro",
            tiktok_username=settings.TIKTOK_USER or None,
        )
        db.add(demo)
        db.commit()
        db.refresh(demo)
        logger.info("SEED_DEMO_USER criado (%s)", demo.email)

    # ── Battle demo a partir do template ──
    slug = "lula-x-bolsonaro"
    existing = (
        db.query(Battle)
        .filter(Battle.user_id == demo.id, Battle.template_slug == slug)
        .first()
    )
    if existing is None:
        try:
            manifest = _load_manifest(slug)
        except (OSError, json.JSONDecodeError):
            logger.warning("SEED: manifest do template %s não encontrado", slug)
            return

        battle = Battle(user_id=demo.id, name=manifest["name"], template_slug=slug)
        db.add(battle)
        db.flush()

        teams = manifest.get("teams", [])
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
        logger.info("SEED: battle demo '%s' criada para %s", manifest["name"], demo.email)
