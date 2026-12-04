from __future__ import annotations

import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect


class SensorWebSocketHub:
    """Bounded per-client queues; publishing never waits on a slow browser."""
    def __init__(self, queue_size: int = 2) -> None:
        self.queue_size = queue_size
        self.clients: set[asyncio.Queue[dict]] = set()
        self.lock = asyncio.Lock()

    async def subscribe(self) -> asyncio.Queue[dict]:
        queue: asyncio.Queue[dict] = asyncio.Queue(maxsize=self.queue_size)
        async with self.lock:
            self.clients.add(queue)
        return queue

    async def unsubscribe(self, queue: asyncio.Queue[dict]) -> None:
        async with self.lock:
            self.clients.discard(queue)

    async def publish(self, message: dict) -> None:
        async with self.lock:
            for queue in tuple(self.clients):
                if queue.full():
                    try:
                        queue.get_nowait()
                    except asyncio.QueueEmpty:
                        pass
                try:
                    queue.put_nowait(message)
                except asyncio.QueueFull:
                    pass


def websocket_router(engine) -> APIRouter:
    router = APIRouter()

    @router.websocket("/ws/sensors")
    async def sensor_updates(websocket: WebSocket) -> None:
        await websocket.accept()
        queue = await engine.hub.subscribe()
        try:
            await websocket.send_json(engine.snapshot_message())
            while True:
                try:
                    message = await asyncio.wait_for(queue.get(), timeout=30)
                    await asyncio.wait_for(websocket.send_json(message), timeout=10)
                except asyncio.TimeoutError:
                    await websocket.send_json({"type": "heartbeat", "timestamp": engine.timestamp()})
        except (WebSocketDisconnect, RuntimeError, asyncio.TimeoutError):
            pass
        finally:
            await engine.hub.unsubscribe(queue)

    return router
