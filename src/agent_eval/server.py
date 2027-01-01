"""A small MCP server (streamable HTTP, answers in JSON) that hands every tool call to the thread of its episode.

Written with the standard library because it runs inside Isaac Sim's own Python. It listens on this machine only.
Several episodes can be open at the same time, each under its own address ``/mcp/<number>``. The runner uses the rest:
``GET /status/<number>`` says whether an episode is open, ``POST /finish/<number>`` ends it, ``POST /play/<scene>`` asks
for a new one in that scene. Without a number the episode that was opened last is meant.
"""

from __future__ import annotations

import base64
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import queue
import threading
import time

VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26")
HOSTS = {"127.0.0.1", "localhost"}


class Call:
    def __init__(self, name: str, arguments: dict):
        self.name, self.arguments, self.asked = name, arguments, time.time()
        self.answered = threading.Event()
        self.text, self.pictures, self.failed = "", {}, False

    def answer(self, text: str, pictures: dict[str, bytes] | None = None, failed: bool = False) -> None:
        self.text, self.pictures, self.failed = text, pictures or {}, failed
        self.answered.set()


class Desk:
    """One episode, as its agent and the runner see it: whether it is open, and the calls that wait for the robot."""

    def __init__(self, closed: str, **about):
        self.closed, self.about, self.open = closed, about, True  # ``closed`` answers whoever comes too late
        self.listed = None  # when an agent first asked for the tools; right after that it gets its instruction
        self.thought, self.since = 0.0, None  # seconds that the agent has thought, and since when it does so again
        self.calls: queue.Queue[Call] = queue.Queue()
        self.finish = threading.Event()
        self.lock = threading.Lock()

    def put(self, call: Call) -> None:
        with self.lock:
            if self.open:
                self.calls.put(call)
                return
        call.answer(self.closed)

    def thinking(self) -> float:
        """Seconds that the agent has taken for itself so far, without what the robot and the simulation take."""
        since = self.since
        return self.thought + (time.time() - since if since else 0.0)

    def next(self, seconds: float) -> Call | None:
        try:
            return self.calls.get(timeout=seconds)
        except queue.Empty:
            return None

    def close(self) -> None:
        """No more calls; those that wait are told so."""
        with self.lock:
            self.open = False
        while not self.calls.empty():
            self.calls.get_nowait().answer(self.closed)


class Http(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 128  # twenty players call at the same moment when a simulator is ready


class Server:
    def __init__(self, tools: list[dict], closed: str, port: int = 0):
        self.tools, self.closed = tools, closed
        self.desks: dict[int, Desk] = {}
        self.orders: queue.Queue[tuple[int, dict]] = queue.Queue()  # (scene, what to play in it)
        handler = type("Handler", (_Handler,), {"server_state": self})
        self.http = Http(("127.0.0.1", port), handler)
        self.port = self.http.server_address[1]
        threading.Thread(target=self.http.serve_forever, daemon=True).start()

    def open(self, episode: int, desk: type[Desk] = Desk, **about) -> Desk:
        self.desks[episode] = desk(self.closed, **about)
        return self.desks[episode]

    def desk(self, episode: int | None) -> Desk | None:
        return self.desks.get(episode if episode is not None else next(reversed(self.desks), None))

    def status(self, episode: int | None) -> dict:
        desk = self.desk(episode)
        return {} if desk is None else {**desk.about, "open": desk.open, "thought": round(desk.thinking(), 1)}

    # Messages -----------------------------------------------------------------------------------------------

    def reply(self, message: dict, episode: int | None = None) -> dict | None:
        """The answer to one JSON-RPC message, or None to a notification."""
        method, params = message.get("method"), message.get("params") or {}
        if "id" not in message or method is None:
            return None
        head = {"jsonrpc": "2.0", "id": message["id"]}
        if method == "initialize":
            asked = params.get("protocolVersion")
            info = {"name": "robot", "version": "1"}
            result = {"protocolVersion": asked if asked in VERSIONS else VERSIONS[0], "serverInfo": info}
            return head | {"result": result | {"capabilities": {"tools": {}}}}
        if method == "ping":
            return head | {"result": {}}
        if method == "tools/list":
            if (desk := self.desk(episode)) and desk.open:
                desk.listed = desk.listed or time.time()
            return head | {"result": {"tools": self.tools}}
        if method == "tools/call":
            return head | {"result": self.run(params.get("name", ""), params.get("arguments") or {}, episode)}
        return head | {"error": {"code": -32601, "message": f"no method {method}"}}

    def run(self, name: str, arguments: dict, episode: int | None = None) -> dict:
        """Hand a call to the robot. ``episode`` is the one it is meant for, or None for the one opened last."""
        call, desk = Call(name, arguments), self.desk(episode)
        if desk is None:
            call.answer(self.closed)
        else:
            desk.put(call)
        call.answered.wait()
        content = [{"type": "text", "text": call.text}]
        for camera, image in call.pictures.items():
            content.append({"type": "text", "text": f"{camera}:" if " " in camera else f"{camera} camera:"})
            content.append({"type": "image", "data": base64.b64encode(image).decode(), "mimeType": "image/jpeg"})
        return {"content": content, "isError": call.failed}


class _Handler(BaseHTTPRequestHandler):
    server_state: Server
    protocol_version = "HTTP/1.1"

    def log_message(self, *args) -> None:
        pass

    def _send(self, code: int, body: object = None) -> None:
        data = b"" if body is None else json.dumps(body).encode()
        self.send_response(code)
        if data:
            self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _foreign(self) -> bool:
        """A web page that the user has open must not be able to reach the robot."""
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
        return host not in HOSTS or bool(self.headers.get("Origin"))

    def do_GET(self) -> None:
        if self._foreign():
            return self._send(403)
        place, _, number = self.path.strip("/").partition("/")
        if place == "status" and (not number or number.isdigit()):
            return self._send(200, self.server_state.status(int(number) if number else None))
        self._send(405 if place == "mcp" else 404)

    def do_DELETE(self) -> None:
        self._send(405)

    def do_POST(self) -> None:
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self._foreign():
            return self._send(403)
        place, _, number = self.path.strip("/").partition("/")
        if place not in ("mcp", "finish", "play") or number and not number.isdigit():
            return self._send(404)
        episode = int(number) if number else None
        if place == "finish":  # an agent that ends late must not end the episode after its own
            if desk := self.server_state.desk(episode):
                desk.finish.set()
            return self._send(200, {})
        try:
            message = json.loads(body)
        except ValueError:
            return self._send(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "not JSON"}})
        if place == "play":
            self.server_state.orders.put((episode or 0, message))
            return self._send(200, {})
        several = isinstance(message, list)
        answers = [self.server_state.reply(one, episode) for one in (message if several else [message])]
        answers = [answer for answer in answers if answer is not None]
        if not answers:
            return self._send(202)
        self._send(200, answers if several else answers[0])
