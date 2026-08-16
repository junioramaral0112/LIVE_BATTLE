"""
Live Battle — Battles: criação, edição, exclusão e upload de imagens.
"""
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db
from ..deps import get_current_user, get_owned_battle
from ..models import Battle, Team, User
from ..schemas import BattleCreateIn, BattleOut

router = APIRouter(prefix="/api", tags=["battles"])
settings = get_settings()

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB


@router.get("/battles", response_model=list[BattleOut])
def list_battles(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Battle).filter(Battle.user_id == user.id).order_by(Battle.id.desc()).all()


@router.post("/battles", response_model=BattleOut, status_code=201)
def create_battle(
    body: BattleCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    battle = Battle(user_id=user.id, name=body.name)
    db.add(battle)
    db.flush()
    db.add_all(
        [
            Team(battle_id=battle.id, name=body.team_a.name, image_url=body.team_a.image_url, color=body.team_a.color or "#ef4444"),
            Team(battle_id=battle.id, name=body.team_b.name, image_url=body.team_b.image_url, color=body.team_b.color or "#22c55e"),
        ]
    )
    db.commit()
    db.refresh(battle)
    return battle


@router.get("/battles/{battle_id}", response_model=BattleOut)
def get_battle(
    battle_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_owned_battle(battle_id, user, db)


@router.delete("/battles/{battle_id}", status_code=204)
def delete_battle(
    battle_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    battle = get_owned_battle(battle_id, user, db)
    db.delete(battle)
    db.commit()


@router.post("/uploads")
async def upload_image(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
) -> dict:
    """Upload de imagem (battle/avatar). Retorna a URL pública do arquivo."""
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Formato de imagem não permitido")

    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="Imagem acima de 5 MB")

    uploads_dir = Path(settings.STORAGE_DIR) / "uploads"
    uploads_dir.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}{ext}"
    (uploads_dir / name).write_bytes(content)

    return {"url": f"/uploads/{name}"}
