"""
Live Battle — Session Bus: broadcast em tempo real para overlays conectados.

- Cada LiveSession tem seu canal (chave = public_id).
- Broadcast nunca quebra por causa de um cliente morto.
- Clientes com falha de envio são removidos automaticamente.
- Sem tasks órfãs: o envio é aguardado (gather com return_exceptions).
"""
import asyncio
import logging
from collections import defaultdict

from fastapi import WebSocket

logger = logging.getLogger("livebattle.bus")


class SessionBus:
    def __init__(self) -> None:
        self._subs: dict[str, set[WebSocket]] = defaultdict(set)

    def subscribe(self, public_id: str, ws: WebSocket) -> None:
        self._subs[public_id].add(ws)

    def unsubscribe(self, public_id: str, ws: WebSocket) -> None:
        subs = self._subs.get(public_id)
        if subs:
            subs.discard(ws)
            if not subs:
                self._subs.pop(public_id, None)

    def subscriber_count(self, public_id: str) -> int:
        return len(self._subs.get(public_id, set()))

    async def broadcast(self, public_id: str, payload: dict) -> int:
        """Envia `payload` a todos os clientes do canal; remove mortos. Retorna nº de entregas ok."""
        subs = list(self._subs.get(public_id, set()))
        if not subs:
            return 0

        results = await asyncio.gather(
            *(ws.send_json(payload) for ws in subs), return_exceptions=True
        )

        delivered = 0
        for ws, result in zip(subs, results, strict=False):
            if isinstance(result, Exception):
                logger.warning(
                    "Overlay %s removido do canal %s (falha no envio: %s)",
                    id(ws),
                    public_id,
                    type(result).__name__,
                )
                self.unsubscribe(public_id, ws)
            else:
                delivered += 1
        return delivered


# Singleton da aplicação
bus = SessionBus()
