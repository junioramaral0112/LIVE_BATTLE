"""
Live Battle — Perfil do streamer e planos comerciais.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..config import PLANS
from ..database import get_db
from ..deps import get_current_user
from ..models import User
from ..schemas import ProfileIn, UserOut

router = APIRouter(prefix="/api", tags=["profile"])


@router.get("/profile", response_model=UserOut)
def get_profile(user: User = Depends(get_current_user)):
    return UserOut.model_validate(user)


@router.patch("/profile", response_model=UserOut)
def update_profile(
    body: ProfileIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if body.name is not None:
        user.name = body.name
    if body.tiktok_username is not None:
        user.tiktok_username = (body.tiktok_username or "").lstrip("@").strip() or None
    if body.avatar_url is not None:
        user.avatar_url = body.avatar_url
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.get("/plans")
def plans(user: User = Depends(get_current_user)):
    """Planos disponíveis (arquitetura preparada para cobrança futura — sem gateway)."""
    return {
        "current_plan": user.plan,
        "plans": PLANS,
    }
