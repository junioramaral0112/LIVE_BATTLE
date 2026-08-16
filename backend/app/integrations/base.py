"""
Live Battle — Interface abstrata de provider de live.

A engine depende SOMENTE desta interface. O connector do TikTok é um
implemento substituível — futuras plataformas (YouTube, Twitch, Kick)
basta implementarem `LiveProvider`.
"""
from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable

from ..engine.events import LiveEvent

EventHandler = Callable[[LiveEvent], Awaitable[None]]


class LiveProvider(ABC):
    """Fonte de eventos de uma plataforma de live."""

    @abstractmethod
    async def start(self) -> None:
        """Inicia a conexão com a plataforma (com reconexão automática)."""

    @abstractmethod
    async def stop(self) -> None:
        """Encerra a conexão."""

    @abstractmethod
    def on_event(self, handler: EventHandler) -> None:
        """Registra o callback que recebe cada LiveEvent."""

    @property
    @abstractmethod
    def connected(self) -> bool:
        """True quando a conexão com a plataforma está ativa."""
