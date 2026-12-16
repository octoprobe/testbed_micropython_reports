"""
Status of running testruns.

'mptest test' calls '/status?label=...&progress=...' every time a test is started.
The status is forwarded via websocket to all browsers displaying 'reports.html'.

The status is kept in memory only: This requires uvicorn to run with one worker.
"""

from __future__ import annotations

import asyncio
import logging

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class StatusBroadcaster:
    def __init__(self) -> None:
        self._websockets: set[WebSocket] = set()
        self._status: dict[str, str] = {}
        """
        label -> progress
        Example: 'github_selfhosted_testrun_876' -> 'tests 12/134 ...'
        """

    @property
    def status(self) -> dict[str, str]:
        return self._status

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._websockets.add(websocket)
        # Send the current status of all testruns to the new browser
        for label, progress in list(self._status.items()):
            await websocket.send_json({"label": label, "progress": progress})

    def disconnect(self, websocket: WebSocket) -> None:
        self._websockets.discard(websocket)

    async def reset(self, *, label: str) -> None:
        """
        The testrun is done (the results have been uploaded): No more status updates are expected.
        Clear the status in all browsers.
        """
        self._status.pop(label, None)
        await self._broadcast(msg={"label": label, "progress": ""})

    async def update(self, *, label: str, progress: str) -> None:
        self._status[label] = progress
        await self._broadcast(msg={"label": label, "progress": progress})

    async def _broadcast(self, *, msg: dict[str, str]) -> None:
        async def send(websocket: WebSocket) -> None:
            try:
                await websocket.send_json(msg)
            except Exception as e:
                logger.debug(f"websocket send failed: {e!r}")
                self.disconnect(websocket)

        await asyncio.gather(*(send(ws) for ws in list(self._websockets)))


STATUS_BROADCASTER = StatusBroadcaster()
