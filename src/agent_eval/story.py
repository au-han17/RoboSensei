"""What an agent said and did in an episode, in order: its own record (``agent.jsonl``) joined with ``calls.jsonl``."""

from __future__ import annotations

import json
from pathlib import Path
import re

from src.agent_eval.agents import SERVER

ENDS = ("DONE", "ERROR")  # states in which Antigravity's record leaves a call; a refused one is an ERROR


def _events(record: Path):
    with open(record, errors="replace") as file:
        for line in file:
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if isinstance(event, dict):
                yield event


def _claude(event: dict):
    for part in (event.get("message") or {}).get("content") or [] if event.get("type") == "assistant" else []:
        if part.get("type") == "text":
            yield "said", part.get("text", "")
        elif part.get("type") == "thinking":
            yield "thought", part.get("thinking", "")
        elif part.get("type") == "tool_use" and part.get("name", "").startswith(f"mcp__{SERVER}__"):
            yield "call", part["name"].removeprefix(f"mcp__{SERVER}__")


def _codex(event: dict):
    item = event.get("item") or {}
    if event.get("type") == "item.completed":
        if item.get("type") == "agent_message":
            yield "said", item.get("text", "")
        elif item.get("type") == "reasoning":
            yield "thought", item.get("text", "")
        elif item.get("server") == SERVER:
            yield "call", item.get("tool", "")


def _antigravity(event: dict):
    step = event.get("step_update") or {}
    if step.get("step_type") == "agent_response":
        yield "piece", step.get("text_delta", "")
        if step.get("state") == "DONE":
            yield "said", ""
    elif step.get("state") in ENDS and step.get("tool_name", "").startswith(f"mcp_{SERVER}_"):
        yield "call", step["tool_name"].removeprefix(f"mcp_{SERVER}_")


def words(record: Path, agent: str) -> list[tuple[str, str]]:
    """``("said" or "thought", text)`` and ``("call", tool)`` in the order in which they came."""
    read = {"claude": _claude, "codex": _codex, "antigravity": _antigravity}.get(agent)
    found, pieces = [], []
    for event in _events(record) if read and record.exists() else ():
        for kind, text in read(event):
            if kind == "piece":
                pieces.append(text)
                continue
            if kind == "said" and pieces:
                text, pieces = "".join(pieces) + text, []
            if kind == "call" or text.strip():
                found.append((kind, text.strip()))
    return found


def story(folder: Path) -> list[dict]:
    """The words of the agent and the calls with their answers and pictures, as they followed each other."""
    result = json.loads((folder / "result.json").read_text()) if (folder / "result.json").exists() else {}
    calls = list(_events(folder / "calls.jsonl"))
    told, found = words(folder / "agent.jsonl", result.get("agent", "")), []
    for kind, text in told:
        if kind != "call":
            found.append({"kind": kind, "text": text})
        elif calls:
            found.append({"kind": "call", **calls.pop(0)})
    return found + [{"kind": "call", **call} for call in calls]


def opened(record: Path, agent: str) -> set[tuple[int, int]] | None:
    """Which pictures the agent looked at, as (number of the call, number of the picture in its answer), both as in
    ``calls.jsonl``. Antigravity stores pictures as files, and the model opens those that it wants to see. The others
    are shown every picture: None."""
    if agent != "antigravity":
        return None
    calls, found = {}, set()  # step of the program: number of the call
    for event in _events(record) if record.exists() else ():
        step = event.get("step_update") or {}
        if step.get("state") not in ENDS or not step.get("tool_name"):
            continue
        if step["tool_name"].startswith(f"mcp_{SERVER}_"):
            calls[str(step.get("step_index"))] = len(calls) + 1
        elif step["tool_name"] == "read_file":
            asked = json.dumps((step.get("tool_info") or {}).get("parameters"))
            if (file := re.search(r"/steps/(\d+)/media_(\d+)\.", asked)) and file[1] in calls:
                found.add((calls[file[1]], int(file[2])))
    return found


def spent(record: Path, agent: str) -> dict:
    """What the program says that the episode took: tokens read and written, and dollars where it names them."""
    read = written = cached = 0
    cost = None
    for event in _events(record) if record.exists() else ():
        if agent == "claude" and event.get("type") == "result":
            use, cost = event.get("usage") or {}, event.get("total_cost_usd")
            cached = use.get("cache_read_input_tokens", 0)
            read = use.get("input_tokens", 0) + use.get("cache_creation_input_tokens", 0) + cached
            written = use.get("output_tokens", 0)
        elif agent == "codex" and event.get("type") == "turn.completed":
            use = event.get("usage") or {}
            read, cached = read + use.get("input_tokens", 0), cached + use.get("cached_input_tokens", 0)
            written += use.get("output_tokens", 0)
        elif agent == "antigravity" and event.get("event") == "result":
            use = (event.get("result") or {}).get("usage") or {}
            cached = use.get("cache_read_tokens", 0)
            read, written = use.get("input_tokens", 0) + cached, use.get("output_tokens", 0)
    return {"read": read, "cached": cached, "written": written} | ({} if cost is None else {"dollars": round(cost, 2)})
