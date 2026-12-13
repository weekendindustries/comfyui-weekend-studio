"""The network half of bridge.py, on aiohttp (which ComfyUI ships with): the edge functions
(comfy-pair, comfy-token), the relay socket, a job's files on /blob, and the relay's /guest/ routes
(GuestApi, 0.5.0: no account)."""
from __future__ import annotations

import json
import os

from .bridge import ApiError

MAX_FILE = 64 * 1024 * 1024
HERE = os.path.dirname(os.path.abspath(__file__))


def service_config() -> dict:
    """Where Weekend Studio is: service.json, written at release (comfy-node/tools/write-service-json.mjs)
    and shipped in the package. Nothing here comes from environment variables (0.3.2); a development
    copy writes its own service.json.

    `publicAnonKey` is Supabase's PUBLIC project key (sb_publishable_…), the same one every page of
    the website ships. It is not a secret and grants nothing by itself: it only says which project
    the edge functions belong to. Each call is authorized by a one-time pairing secret or by this
    machine's own token."""
    try:
        with open(os.path.join(HERE, "service.json"), "r", encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError):
        cfg = {}
    return {
        "functionsUrl": cfg.get("functionsUrl", ""),
        "publicAnonKey": cfg.get("publicAnonKey", ""),
        "appUrl": cfg.get("appUrl", ""),
        # Sites allowed to use same-computer mode (local_server.py); defaults to Weekend Studio's own.
        "localOrigins": cfg.get("localOrigins"),
        # The relay, for "Use without an account" from a device that can't reach this computer (0.5.0).
        "hubUrl": cfg.get("hubUrl", "wss://comfy.weekendindustries.app"),
    }


class _Session:
    def __init__(self):
        self._s = None

    async def get(self):
        import aiohttp
        if self._s is None or self._s.closed:
            self._s = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=None, sock_connect=15, sock_read=120))
        return self._s

    async def close(self):
        if self._s is not None and not self._s.closed:
            await self._s.close()


class Api:
    def __init__(self, config: dict, session: _Session | None = None):
        self.base = config["functionsUrl"].rstrip("/")
        self.key = config.get("publicAnonKey") or config.get("apiKey") or ""
        self.session = session or _Session()

    async def _post(self, fn: str, body: dict) -> dict:
        s = await self.session.get()
        # The public project key only — no Authorization: the node has no session, and the functions
        # authenticate it by its machine token or poll secret.
        async with s.post(f"{self.base}/{fn}", json=body, headers={"apikey": self.key}) as r:
            try:
                data = await r.json(content_type=None)
            except ValueError:
                data = {}
            if r.status != 200:
                raise ApiError(r.status, str((data or {}).get("error") or r.reason or "error"))
            return data

    def machine_token(self, machine_token: str):
        return self._post("comfy-token", {"machineToken": machine_token})

    def pair_start(self, name: str):
        return self._post("comfy-pair", {"action": "start", "name": name})

    def pair_redeem(self, pairing_id: str, poll_secret: str):
        return self._post("comfy-pair", {"action": "redeem", "pairingId": pairing_id, "pollSecret": poll_secret})

    def forget(self, machine_token: str):
        return self._post("comfy-pair", {"action": "forget", "machineToken": machine_token})


class GuestApi:
    """The relay's /guest/ routes (workers/comfy-bridge/src/guest.js): the guest bridge's api. Speaks
    bridge.py's `machine_token` so the same Bridge runs on it; a 401 there means "forget this key"."""

    def __init__(self, config: dict, session: _Session | None = None):
        hub = (config.get("hubUrl") or "").rstrip("/")
        self.base = "https" + hub[3:] if hub.startswith("wss") else "http" + hub[2:] if hub.startswith("ws") else hub
        self.session = session or _Session()

    async def _post(self, path: str, body: dict) -> dict:
        s = await self.session.get()
        async with s.post(f"{self.base}/guest/{path}", json=body) as r:
            try:
                data = await r.json(content_type=None)
            except ValueError:
                data = {}
            if r.status != 200:
                raise ApiError(r.status, str((data or {}).get("error") or r.reason or "error"))
            return data

    def machine_token(self, key: str):
        return self._post("token", {"key": key})

    async def start(self, name: str) -> dict:
        """A guest hub of this ComfyUI's own → what guest.json keeps (credentials.py's shape)."""
        r = await self._post("start", {"name": name})
        if not isinstance(r.get("machineKey"), str) or not isinstance(r.get("machineId"), str):
            raise ApiError(502, "bad answer")
        return {"machineToken": r["machineKey"], "machineId": r["machineId"], "name": r.get("name") or name, "guest": True}


class _Conn:
    def __init__(self, ws):
        self.ws = ws

    async def send(self, text: str):
        await self.ws.send_str(text)

    async def receive(self):
        import aiohttp
        msg = await self.ws.receive()
        if msg.type == aiohttp.WSMsgType.TEXT:
            return ("text", msg.data)
        if msg.type in (aiohttp.WSMsgType.CLOSE, aiohttp.WSMsgType.CLOSING, aiohttp.WSMsgType.CLOSED, aiohttp.WSMsgType.ERROR):
            return ("close", self.ws.close_code or 1006)
        return ("other", None)

    async def close(self, code: int = 1000):
        await self.ws.close(code=code)


class Transport:
    def __init__(self, session: _Session | None = None):
        self.session = session or _Session()

    async def connect(self, url: str, token: str):
        s = await self.session.get()
        ws = await s.ws_connect(url, protocols=("wknd-comfy", token), heartbeat=None, max_msg_size=16 * 1024 * 1024)
        return _Conn(ws)

    async def get_bytes(self, url: str, ticket: str) -> bytes:
        s = await self.session.get()
        async with s.get(url, headers={"Authorization": f"Bearer {ticket}"}) as r:
            if r.status != 200:
                raise RuntimeError(f"couldn't fetch an input ({r.status})")
            if (r.content_length or 0) > MAX_FILE:
                raise RuntimeError("an input is too large")
            parts, size = [], 0
            async for chunk in r.content.iter_chunked(1 << 20):
                size += len(chunk)
                if size > MAX_FILE:
                    raise RuntimeError("an input is too large")
                parts.append(chunk)
            return b"".join(parts)

    async def put_bytes(self, url: str, ticket: str, data: bytes, mime: str) -> None:
        s = await self.session.get()
        async with s.put(url, data=data, headers={"Authorization": f"Bearer {ticket}", "content-type": mime}) as r:
            if r.status != 201:
                raise RuntimeError(f"couldn't upload the result ({r.status})")
