"""Message bus for agent-to-agent communication via Redis Pub/Sub."""

import json
from typing import Any, Callable, Optional

from redis.asyncio import Redis

from app.config import settings


class MessageBus:
    """Redis-based publish/subscribe message bus for inter-agent communication."""

    def __init__(self, redis_url: Optional[str] = None):
        self.redis_url = redis_url or settings.redis.url
        self._redis: Optional[Redis] = None
        self._pubsub = None
        self._handlers: dict[str, list[Callable]] = {}

    async def connect(self) -> None:
        """Initialize Redis connection. Gracefully handles unavailable Redis."""
        try:
            self._redis = Redis.from_url(self.redis_url, decode_responses=True, socket_connect_timeout=2)
            await self._redis.ping()
            self._pubsub = self._redis.pubsub()
        except Exception as e:
            print(f"Warning: Redis not available at {self.redis_url}: {e}")
            print("Message bus will operate in offline mode (no inter-agent messaging).")
            self._redis = None
            self._pubsub = None

    async def disconnect(self) -> None:
        """Close Redis connection."""
        if not self._redis:
            return
        try:
            if self._pubsub:
                await self._pubsub.unsubscribe()
                await self._pubsub.close()
            if self._redis:
                await self._redis.close()
        except Exception:
            pass

    async def publish(self, channel: str, message: dict[str, Any]) -> int:
        """Publish a message to a channel. No-op if Redis is unavailable."""
        if not self._redis:
            return 0
        try:
            return await self._redis.publish(channel, json.dumps(message, default=str))
        except Exception as e:
            print(f"Warning: Could not publish to {channel}: {e}")
            return 0

    async def subscribe(self, channel: str, handler: Callable) -> None:
        """Subscribe to a channel with a message handler.
        If Redis is unavailable, handlers are stored locally but not subscribed."""
        if channel not in self._handlers:
            self._handlers[channel] = []
        self._handlers[channel].append(handler)

        if self._pubsub:
            try:
                await self._pubsub.subscribe(**{channel: self._on_message})
            except Exception as e:
                print(f"Warning: Could not subscribe to {channel}: {e}")

    async def _on_message(self, message: dict[str, Any]) -> None:
        """Handle incoming Pub/Sub messages."""
        if message["type"] != "message":
            return

        channel = message["channel"]
        data = json.loads(message["data"])

        handlers = self._handlers.get(channel, [])
        for handler in handlers:
            try:
                if hasattr(handler, "__call__"):
                    result = handler(data)
                    if hasattr(result, "__await__"):
                        await result
            except Exception as e:
                print(f"Error in message handler for {channel}: {e}")

    async def send_to_agent(self, agent_id: str, message: dict[str, Any]) -> None:
        """Send a message directly to a specific agent."""
        channel = f"agent:{agent_id}"
        await self.publish(channel, message)

    async def broadcast(self, message: dict[str, Any], channel: str = "broadcast") -> None:
        """Broadcast a message to all subscribers."""
        await self.publish(channel, message)

    async def start_listening(self) -> None:
        """Start listening for messages (runs in background)."""
        if self._pubsub:
            await self._pubsub.run_in_thread(sleep_time=0.1)

    # Agent-specific communication helpers

    async def request_analysis(self, data: dict[str, Any],
                                source_agent: str = "data_agent") -> None:
        """Request analysis from analysis agent."""
        await self.publish("agent:analysis_agent", {
            "type": "analysis_request",
            "source": source_agent,
            "data": data,
        })

    async def request_report(self, data: dict[str, Any],
                              source_agent: str = "analysis_agent") -> None:
        """Request report generation from report agent."""
        await self.publish("agent:report_agent", {
            "type": "report_request",
            "source": source_agent,
            "data": data,
        })

    async def trigger_alert(self, alert_data: dict[str, Any],
                             source_agent: str = "analysis_agent") -> None:
        """Trigger an alert from alert agent."""
        await self.publish("agent:alert_agent", {
            "type": "alert_trigger",
            "source": source_agent,
            "data": alert_data,
        })

    async def request_quality_check(self, data: dict[str, Any],
                                     source_agent: str = "data_agent") -> None:
        """Request quality check from quality agent."""
        await self.publish("agent:quality_agent", {
            "type": "quality_check_request",
            "source": source_agent,
            "data": data,
        })


# Global singleton
message_bus: MessageBus = MessageBus()
