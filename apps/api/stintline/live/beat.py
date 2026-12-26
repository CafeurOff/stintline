"""The beat of the live process: publish the state as it changes, whatever fails meanwhile.

The process runs for weeks, across database and cache restarts, and is only watched during
sessions: an error skips one beat, it never ends it, and the metrics tell when the feed
stopped answering.
"""

from __future__ import annotations

import asyncio
import time

import structlog
from asgiref.sync import sync_to_async
from django.db import close_old_connections

from stintline.live.publisher import PUBLISH_INTERVAL_S, Publisher, mark_connected

CONNECTED_MARK_S = 60
"""While the feed answers, it is recorded this often."""

log = structlog.get_logger(__name__)


class Beat:
    def __init__(self, publisher: Publisher) -> None:
        self._publisher = publisher
        self._connected = False
        self._marked_at = float("-inf")
        self._failing = False

    def on_connection(self, connected: bool) -> None:
        self._connected = connected

    def _load_circuit(self) -> None:
        # Read once per session: the connection left open since the last one may be dead.
        close_old_connections()
        self._publisher.load_circuit()
        close_old_connections()

    async def flush(self, *, force: bool = False) -> None:
        if self._publisher.needs_circuit():
            await sync_to_async(self._load_circuit)()
        data = self._publisher.take_if_due(force=force)
        if data is not None:
            await sync_to_async(self._publisher.send)(data)

    async def step(self) -> None:
        try:
            await self.flush()
            if self._connected and time.monotonic() - self._marked_at >= CONNECTED_MARK_S:
                await sync_to_async(mark_connected)()
                self._marked_at = time.monotonic()
        except Exception:
            self._publisher.retry()
            if not self._failing:
                log.exception("live_publish_failed")
            self._failing = True
        else:
            if self._failing:
                log.info("live_publish_recovered")
            self._failing = False

    async def run(self) -> None:
        while True:
            await asyncio.sleep(PUBLISH_INTERVAL_S)
            await self.step()
