"""
Live Battle — Provider TikTok (biblioteca TikTokLive 6.6.5).

IMPORTANTE (documentação honesta): a conexão é feita pela biblioteca de
terceiros `TikTokLive`, que se conecta ao WebSocket público da live.
NÃO é uma API oficial do TikTok e pode parar de funcionar se o TikTok
alterar seu protocolo. O connector está isolado nesta classe — o Battle
Engine não depende dele.

Regra de combos (baseada nos campos reais do protocolo entregues pela lib):
  - `repeat_end == 1`  → mensagem FINAL do envio (gift único chega com repeat_end=1);
  - `repeat_count`     → quantidade de gifts do combo;
  - mensagens intermediárias do combo (repeat_end != 1) são IGNORADAS;
  - 1 gift = 1 voto; combo de N gifts = N votos; pontos = pontos_do_gift × N.
Dedup: `order_id` da mensagem guardado em um deque recente.
"""
import asyncio
import logging
from collections import deque

from TikTokLive import TikTokLiveClient
from TikTokLive.client.errors import UserOfflineError, UserNotFoundError
from TikTokLive.events import (
    CommentEvent,
    ConnectEvent,
    DisconnectEvent,
    FollowEvent,
    GiftEvent,
    JoinEvent,
    LikeEvent,
    ShareEvent,
)

from ..engine.events import EventType, LiveEvent
from .base import EventHandler, LiveProvider

logger = logging.getLogger("livebattle.tiktok")

MAX_BACKOFF_SECONDS = 60
OFFLINE_WAIT_SECONDS = 30


def _extract_avatar(user) -> str | None:
    """Melhor esforço para obter a URL do avatar."""
    try:
        thumb = user.avatar_thumb
        if thumb.m_urls:
            return thumb.m_urls[0]
        if thumb.urls:
            return thumb.urls[0]
    except Exception:  # noqa: BLE001 — melhor esforço, nunca deve derrubar o evento
        return None
    return None


class TikTokProvider(LiveProvider):
    def __init__(self, unique_id: str) -> None:
        self.unique_id = unique_id.lstrip("@").strip()
        self._handler: EventHandler | None = None
        self._client: TikTokLiveClient | None = None
        self._task: asyncio.Task | None = None
        self._connected = False
        self._stopping = False
        self._recent_order_ids: deque[str] = deque(maxlen=2000)

    def on_event(self, handler: EventHandler) -> None:
        self._handler = handler

    @property
    def connected(self) -> bool:
        return self._connected

    async def start(self) -> None:
        if self._task is not None:
            return
        self._stopping = False
        self._task = asyncio.create_task(self._supervise())

    async def stop(self) -> None:
        self._stopping = True
        if self._client is not None:
            try:
                self._client.stop()
            except Exception:  # noqa: BLE001
                pass
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):  # noqa: BLE001
                pass
            self._task = None

    # ── Supervisor com reconexão ──
    async def _supervise(self) -> None:
        backoff = 5
        while not self._stopping:
            try:
                client = TikTokLiveClient(unique_id=self.unique_id)
                self._client = client
                self._register_handlers(client)
                task = await client.start()
                self._connected = True
                logger.info("TIKTOK_CONNECTED user=%s", self.unique_id)
                backoff = 5
                await task  # termina quando a conexão cai
                self._connected = False
                logger.warning("TIKTOK_DISCONNECTED user=%s — reconectando em %ss", self.unique_id, backoff)
            except (UserOfflineError, UserNotFoundError) as e:
                self._connected = False
                logger.info("TIKTOK_OFFLINE user=%s (%s) — nova tentativa em %ss", self.unique_id, type(e).__name__, OFFLINE_WAIT_SECONDS)
                await asyncio.sleep(OFFLINE_WAIT_SECONDS)
                continue
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001
                self._connected = False
                logger.exception("TIKTOK_ERROR user=%s — reconectando em %ss", self.unique_id, backoff)

            if self._stopping:
                break
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, MAX_BACKOFF_SECONDS)

        self._connected = False

    def _register_handlers(self, client: TikTokLiveClient) -> None:
        client.add_listener(ConnectEvent, self._on_connect)
        client.add_listener(DisconnectEvent, self._on_disconnect)
        client.add_listener(GiftEvent, self._on_gift)
        client.add_listener(JoinEvent, self._on_join)
        client.add_listener(LikeEvent, self._on_like)
        client.add_listener(FollowEvent, self._on_follow)
        client.add_listener(ShareEvent, self._on_share)
        client.add_listener(CommentEvent, self._on_comment)

    async def _emit(self, event: LiveEvent) -> None:
        if self._handler is not None:
            try:
                await self._handler(event)
            except Exception:  # noqa: BLE001
                logger.exception("Erro no handler de evento (%s)", event.type)

    # ── Tradução de eventos ──
    async def _on_connect(self, _event: ConnectEvent) -> None:
        self._connected = True

    async def _on_disconnect(self, _event: DisconnectEvent) -> None:
        self._connected = False

    async def _on_gift(self, event: GiftEvent) -> None:
        try:
            # Só processa a mensagem FINAL do envio (fim do combo/gift único)
            repeat_end = int(getattr(event, "repeat_end", 1) or 1)
            if repeat_end != 1:
                return

            quantity = max(1, int(getattr(event, "repeat_count", 1) or 1))
            order_id = getattr(event, "order_id", None) or None

            # Dedup por order_id
            if order_id:
                if order_id in self._recent_order_ids:
                    logger.debug("GIFT duplicado order_id=%s ignorado", order_id)
                    return
                self._recent_order_ids.append(order_id)

            gift = event.m_gift
            user = event.from_user
            await self._emit(
                LiveEvent(
                    type=EventType.GIFT,
                    username=user.unique_id,
                    gift_id=int(gift.id) if gift.id else None,
                    gift_name=gift.name or None,
                    quantity=quantity,
                    avatar_url=_extract_avatar(user),
                    order_id=order_id,
                )
            )
        except Exception:  # noqa: BLE001
            logger.exception("Erro ao traduzir GiftEvent")

    async def _on_join(self, event: JoinEvent) -> None:
        try:
            user = event.user
            await self._emit(
                LiveEvent(
                    type=EventType.JOIN,
                    username=user.unique_id,
                    avatar_url=_extract_avatar(user),
                )
            )
        except Exception:  # noqa: BLE001
            logger.exception("Erro ao traduzir JoinEvent")

    async def _on_like(self, event: LikeEvent) -> None:
        try:
            await self._emit(
                LiveEvent(
                    type=EventType.LIKE,
                    username=event.user.unique_id,
                    quantity=int(getattr(event, "count", 1) or 1),
                )
            )
        except Exception:  # noqa: BLE001
            logger.exception("Erro ao traduzir LikeEvent")

    async def _on_follow(self, event: FollowEvent) -> None:
        try:
            await self._emit(LiveEvent(type=EventType.FOLLOW, username=event.user.unique_id))
        except Exception:  # noqa: BLE001
            logger.exception("Erro ao traduzir FollowEvent")

    async def _on_share(self, event: ShareEvent) -> None:
        try:
            await self._emit(LiveEvent(type=EventType.SHARE, username=event.user.unique_id))
        except Exception:  # noqa: BLE001
            logger.exception("Erro ao traduzir ShareEvent")

    async def _on_comment(self, event: CommentEvent) -> None:
        try:
            await self._emit(
                LiveEvent(
                    type=EventType.COMMENT,
                    username=event.user.unique_id,
                    extra={"comment": getattr(event, "comment", "")},
                )
            )
        except Exception:  # noqa: BLE001
            logger.exception("Erro ao traduzir CommentEvent")
