"""In-process pub/sub broadcaster for real-time Server-Sent Events (SSE) seat updates."""

import asyncio
import json
from typing import Any


class SeatBroadcaster:
    """Tracks connected SSE clients and pushes live seat availability updates."""

    def __init__(self) -> None:
        self._subscribers: set[asyncio.Queue[str]] = set()

    def subscribe(self) -> asyncio.Queue[str]:
        queue: asyncio.Queue[str] = asyncio.Queue(maxsize=32)
        self._subscribers.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue[str]) -> None:
        self._subscribers.discard(queue)

    def publish(self, event_id: int, seats_available: int, action: str) -> None:
        """Broadcast a seat update payload to all active SSE subscribers."""
        if not self._subscribers:
            return
        payload = json.dumps(
            {
                "event_id": event_id,
                "seats_available": seats_available,
                "action": action,
            }
        )
        for queue in list(self._subscribers):
            try:
                queue.put_nowait(payload)
            except asyncio.QueueFull:
                self._subscribers.discard(queue)


broadcaster = SeatBroadcaster()
