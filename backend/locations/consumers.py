"WebSocket/STOMP handler: accepts subscriptions and delivers rider-location messages to booking topics."

import json
import re
import uuid
from channels.generic.websocket import AsyncWebsocketConsumer


TOPIC_BOOKING_PATTERN = re.compile(r"^/topic/booking/(\d+)/rider-location$")
SUPPORTED_STOMP_PROTOCOLS = ("v12.stomp", "v11.stomp", "v10.stomp", "stomp")


def trip_location_group(booking_id: int | str) -> str:
    return f"booking_{booking_id}_rider_location"


def parse_stomp_frame(raw_frame: str) -> tuple[str, dict[str, str], str] | None:
    """Parse a single STOMP frame (without trailing null byte) into (command, headers, body)."""
    normalized = raw_frame.replace("\r\n", "\n").lstrip("\n")
    if not normalized:
        return None

    head, _, body = normalized.partition("\n\n")
    lines = head.split("\n")
    command = lines[0].strip().upper()
    if not command:
        return None

    headers: dict[str, str] = {}
    for line in lines[1:]:
        if ":" in line:
            key, val = line.split(":", 1)
            headers[key.strip()] = val.strip()

    return command, headers, body


def format_stomp_frame(command: str, headers: dict[str, str], body: str = "") -> str:
    """Serialize a STOMP frame terminated with a null byte."""
    header_lines = [f"{k}:{v}" for k, v in headers.items()]
    return "\n".join([command, *header_lines, "", body]) + "\x00"


class StompLocationConsumer(AsyncWebsocketConsumer):
    """STOMP 1.0/1.1/1.2 WebSocket consumer compatible with @stomp/stompjs at /ws-location."""

    async def connect(self):
        self._buffer = ""
        self.subscriptions: dict[str, str] = {}
        self.groups: set[str] = set()

        requested = self.scope.get("subprotocols") or []
        chosen = next((p for p in SUPPORTED_STOMP_PROTOCOLS if p in requested), None)
        await self.accept(subprotocol=chosen)

    async def disconnect(self, close_code):
        if self.channel_layer is not None:
            for group_name in list(self.groups):
                await self.channel_layer.group_discard(group_name, self.channel_name)
        self.groups.clear()
        self.subscriptions.clear()

    async def receive(self, text_data=None, bytes_data=None):
        chunk = text_data if text_data is not None else (bytes_data.decode("utf-8", errors="ignore") if bytes_data else "")
        if not chunk:
            return

        self._buffer += chunk
        while "\x00" in self._buffer:
            raw_frame, self._buffer = self._buffer.split("\x00", 1)
            parsed = parse_stomp_frame(raw_frame)
            if parsed is not None:
                command, headers, body = parsed
                await self._handle_frame(command, headers, body)

        # Clear pure heartbeat whitespace buffer so it never grows unbounded.
        if self._buffer and not self._buffer.strip("\r\n"):
            self._buffer = ""

    async def _handle_frame(self, command: str, headers: dict[str, str], _body: str):
        if command in ("CONNECT", "STOMP"):
            accept_versions = headers.get("accept-version", "1.2").split(",")
            version = "1.2" if "1.2" in accept_versions else ("1.1" if "1.1" in accept_versions else "1.0")
            await self.send(
                text_data=format_stomp_frame(
                    "CONNECTED",
                    {
                        "version": version,
                        "heart-beat": "0,0",
                        "server": "RideSync-Django-STOMP/1.0",
                    },
                )
            )
            return

        if command == "SUBSCRIBE":
            destination = headers.get("destination", "")
            sub_id = headers.get("id", f"sub-{uuid.uuid4().hex[:8]}")
            self.subscriptions[sub_id] = destination

            match = TOPIC_BOOKING_PATTERN.match(destination)
            if match and self.channel_layer is not None:
                group_name = trip_location_group(match.group(1))
                if group_name not in self.groups:
                    await self.channel_layer.group_add(group_name, self.channel_name)
                    self.groups.add(group_name)
            receipt = headers.get("receipt")
            if receipt:
                await self.send(text_data=format_stomp_frame("RECEIPT", {"receipt-id": receipt}))
            return

        if command == "UNSUBSCRIBE":
            sub_id = headers.get("id")
            if sub_id and sub_id in self.subscriptions:
                destination = self.subscriptions.pop(sub_id)
                match = TOPIC_BOOKING_PATTERN.match(destination)
                if match and destination not in self.subscriptions.values() and self.channel_layer is not None:
                    group_name = trip_location_group(match.group(1))
                    if group_name in self.groups:
                        await self.channel_layer.group_discard(group_name, self.channel_name)
                        self.groups.discard(group_name)
            receipt = headers.get("receipt")
            if receipt:
                await self.send(text_data=format_stomp_frame("RECEIPT", {"receipt-id": receipt}))
            return

        if command == "DISCONNECT":
            receipt = headers.get("receipt")
            if receipt:
                await self.send(text_data=format_stomp_frame("RECEIPT", {"receipt-id": receipt}))
            await self.close()

    async def rider_location(self, event: dict):
        """Deliver live rider location updates as STOMP MESSAGE frames."""
        destination = event["destination"]
        body = json.dumps(event["payload"])
        matching_subs = [sub_id for sub_id, dest in self.subscriptions.items() if dest == destination]
        for sub_id in matching_subs:
            await self.send(
                text_data=format_stomp_frame(
                    "MESSAGE",
                    {
                        "destination": destination,
                        "subscription": sub_id,
                        "message-id": f"msg-{uuid.uuid4().hex}",
                        "content-type": "application/json",
                    },
                    body=body,
                )
            )
