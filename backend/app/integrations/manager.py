"""
Live Battle — ProviderManager: gerencia conexões com plataformas e roteia
eventos para as live sessions ativas do streamer.

A engine nunca conhece o TikTok: ela recebe `LiveEvent` normalizado.
"""
import logging

from sqlalchemy.orm import Session

from ..database import SessionLocal
from ..engine.events import LiveEvent
from ..models import LiveSession, User
from ..services.vote_service import process_event
from .tiktok import TikTokProvider

logger = logging.getLogger("livebattle.providers")


class ProviderManager:
    def __init__(self) -> None:
        self._providers: dict[str, TikTokProvider] = {}

    def provider_for(self, tiktok_user: str) -> TikTokProvider | None:
        return self._providers.get(tiktok_user.lstrip("@").strip())

    async def ensure_for_user(self, user: User) -> TikTokProvider | None:
        """Garante uma conexão TikTok ativa para o streamer (idempotente)."""
        tiktok_user = (user.tiktok_username or "").lstrip("@").strip()
        if not tiktok_user:
            return None

        provider = self._providers.get(tiktok_user)
        if provider is None:
            provider = TikTokProvider(tiktok_user)
            provider.on_event(lambda event: self._route_event(tiktok_user, event))
            await provider.start()
            self._providers[tiktok_user] = provider
        return provider

    async def _route_event(self, tiktok_user: str, event: LiveEvent) -> None:
        """Roteia um evento da plataforma para TODAS as sessions ativas do streamer."""
        db = SessionLocal()
        try:
            sessions = (
                db.query(LiveSession)
                .join(User, LiveSession.user_id == User.id)
                .filter(
                    User.tiktok_username == tiktok_user,
                    LiveSession.status.in_(["live", "paused"]),
                )
                .all()
            )
            if not sessions:
                logger.debug(
                    "Evento %s de @%s sem live session ativa — ignorado",
                    event.type.value,
                    tiktok_user,
                )
                return
            for session in sessions:
                await process_event(db, session, event)
        except Exception:  # noqa: BLE001
            logger.exception("Erro ao rotear evento de @%s", tiktok_user)
        finally:
            db.close()

    async def inject_event(self, session: LiveSession, event: LiveEvent) -> None:
        """Injeção direta (simulação/demo) — mesmo pipeline dos eventos reais."""
        db = SessionLocal()
        try:
            await process_event(db, session, event)
        finally:
            db.close()

    async def stop_all(self) -> None:
        for provider in list(self._providers.values()):
            await provider.stop()
        self._providers.clear()


provider_manager = ProviderManager()
