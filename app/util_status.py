"""
Status of running testruns.

'mptest test' calls '/status?label=...&progress=...' every time a test is started.
The status is forwarded via websocket to all browsers displaying 'reports.html'.

The status is kept in memory only: This requires uvicorn to run with one worker.

Only one testrun is expected at a time: A status update drops the status of all other labels.
This removes the status of a testrun which aborted without uploading its results.

Messages sent to the browser:
  {"label": ..., "progress": ..., "snapshot": true}
    Sent once per label when the browser connects: the current status.
  {"label": ..., "progress": ..., "snapshot": false}
    A live update.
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
        Example: 'github_selfhosted_testrun_876' -> '48(192), 12min remaining'
        """

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._websockets.add(websocket)
        # Send the current status of all testruns to the new browser
        for label, progress in list(self._status.items()):
            await websocket.send_json(
                {"label": label, "progress": progress, "snapshot": True}
            )

    def disconnect(self, websocket: WebSocket) -> None:
        self._websockets.discard(websocket)

    async def reset(self, *, label: str) -> None:
        """
        The testrun is done (the results have been uploaded): No more status updates are expected.
        Clear the status in all browsers.
        """
        self._status.pop(label, None)
        await self._broadcast(label=label, progress="")

    async def update(self, *, label: str, progress: str) -> None:
        # Only one testrun at a time: drop the status of all other (stale) testruns
        for other_label in [lbl for lbl in self._status if lbl != label]:
            logger.info(f"Drop stale status of '{other_label}'")
            await self.reset(label=other_label)
        self._status[label] = progress
        await self._broadcast(label=label, progress=progress)

    async def _broadcast(self, *, label: str, progress: str) -> None:
        msg = {"label": label, "progress": progress, "snapshot": False}

        async def send(websocket: WebSocket) -> None:
            try:
                await websocket.send_json(msg)
            except Exception as e:
                logger.debug(f"websocket send failed: {e!r}")
                self.disconnect(websocket)

        await asyncio.gather(*(send(ws) for ws in list(self._websockets)))


STATUS_BROADCASTER = StatusBroadcaster()
