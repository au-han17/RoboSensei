"""What an agent said and did in an episode, in order: its own record (``agent.jsonl``) joined with ``calls.jsonl``."""

from __future__ import annotations

import json
from pathlib import Path
import re

from src.agent_eval.agents import SERVER

ENDS = ("DONE", "ERROR")  # states in which Antigravity's record leaves a call; a refused one is an ERROR
NEAR = 12  # so many calls that were sent together may come back in another order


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
            yield "call", (part["name"].removeprefix(f"mcp__{SERVER}__"), part.get("input"))


def _codex(event: dict):
    item = event.get("item") or {}
    if event.get("type") == "item.completed":
        if item.get("type") == "agent_message":
            yield "said", item.get("text", "")
        elif item.get("type") == "reasoning":
            yield "thought", item.get("text", "")
        elif item.get("server") == SERVER:
            asked = item.get("arguments")
            yield "call", (item.get("tool", ""), json.loads(asked) if isinstance(asked, str) else asked)


def _antigravity(event: dict):
    step = event.get("step_update") or {}
    if step.get("step_type") == "agent_response":
        yield "piece", step.get("text_delta", "")
        if step.get("state") == "DONE":
            yield "said", ""
    elif step.get("state") in ENDS and step.get("tool_name", "").startswith(f"mcp_{SERVER}_"):
        asked = (step.get("tool_info") or {}).get("parameters")
        yield "call", (step["tool_name"].removeprefix(f"mcp_{SERVER}_"), asked)


def words(record: Path, agent: str) -> list[tuple[str, str | tuple[str, dict]]]:
    """``("said" or "thought", text)`` and ``("call", (tool, arguments))`` in the order in which they came."""
    read = {"claude": _claude, "codex": _codex, "antigravity": _antigravity}.get(agent)
    found, pieces = [], []
    for event in _events(record) if read and record.exists() else ():
        for kind, what in read(event):
            if kind == "call":
                found.append((kind, what))
                continue
            if kind == "piece":
                pieces.append(what)
                continue
            if kind == "said" and pieces:
                what, pieces = "".join(pieces) + what, []
            if what.strip():
                found.append((kind, what.strip()))
    return found


def arrived(asked: list[tuple[str, dict | None]], calls: list[dict]) -> list[int | None]:
    """For each call in the record of an agent its place in ``calls.jsonl``. None if it never got there: its program
    sends back what does not fit the tool, and after the end of an episode nobody listens."""
    waiting, places = list(range(len(calls))), []
    for tool, arguments in asked:
        for place in waiting[:NEAR]:
            same = tool == "done" or arguments in (None, calls[place].get("arguments"))  # a long report may be cut
            if calls[place]["tool"] == tool and same:
                waiting.remove(place)
                break
        else:
            place = None
        places.append(place)
    return places


def story(folder: Path) -> list[dict]:
    """The words of the agent and the calls with their answers and pictures, as they followed each other. If an episode
    ended before the agent reported, the report is part of its words: no call holds it."""
    result = json.loads((folder / "result.json").read_text()) if (folder / "result.json").exists() else {}
    calls = list(_events(folder / "calls.jsonl"))
    told, found = words(folder / "agent.jsonl", result.get("agent", "")), []
    places = iter(arrived([what for kind, what in told if kind == "call"], calls))
    unheard = not any(call["tool"] == "done" for call in calls)
    for kind, what in told:
        if kind != "call":
            found.append({"kind": kind, "text": what})
        elif next(places) is not None:
            found.append({"kind": "call", **calls.pop(0)})
        elif unheard and (report := (what[1] or {}).get("report")):
            found.append({"kind": "said", "text": report})
    return found + [{"kind": "call", **call} for call in calls]


def opened(record: Path, agent: str) -> set[tuple[int, int]] | None:
    """Which pictures the agent looked at, as (number of the call, number of the picture in its answer), both as in
    ``calls.jsonl``. Antigravity stores pictures as files, and the model opens those that it wants to see. The others
    are shown every picture: None."""
    if agent != "antigravity":
        return None
    steps, files = [], []  # steps of the program that are calls, and files that it opened as (step, number)
    asked = []
    for event in _events(record) if record.exists() else ():
        for _, call in _antigravity(event):
            if isinstance(call, tuple):
                steps.append(str(event["step_update"].get("step_index")))
                asked.append(call)
        step = event.get("step_update") or {}
        if step.get("state") in ENDS and step.get("tool_name") == "read_file":
            wanted = json.dumps((step.get("tool_info") or {}).get("parameters"))
            files += re.findall(r"/steps/(\d+)/media_(\d+)\.", wanted)[:1]
    calls = list(_events(record.with_name("calls.jsonl"))) if asked else []
    number = {step: calls[place]["call"] for step, place in zip(steps, arrived(asked, calls)) if place is not None}
    return {(number[step], int(picture)) for step, picture in files if step in number}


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
