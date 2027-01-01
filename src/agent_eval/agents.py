"""How each coding agent is started: with the robot's tools, and with nothing else.

The repository explains what is tempting and wrong in every pilot, so an agent must not read it. Three things see to
that: its own tools for files, commands and the web are switched off as far as the program allows it; it runs in a
sandbox (``bwrap``) whose home directory holds only the program and its login, without records of earlier sessions; and
afterwards ``strangers`` lists every tool it used that is not the robot's. The user's settings, plugins and memories are
left out for the same reason. Nothing is changed on disk, and the logins of the programs are used as they are.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

from src.agent_eval.robot import TOOLS

HOME, ROOT = Path.home(), Path(__file__).resolve().parents[2]
WORK = "/mnt/robot"  # where the agent believes it is
SECONDS = 900  # that a single tool call may take
SERVER = "robot"

# The newer models call every tool from a small script, so code_mode_host has to stay on.
CODEX_OFF = """apps browser_use browser_use_external computer_use goals hooks image_generation in_app_browser
multi_agent multi_agent_v2 plugins remote_plugin shell_tool skill_search sleep_tool tool_search_always_defer_mcp_tools
tool_suggest unified_exec view_image workspace_dependencies""".split()
AGY = ".gemini/antigravity-cli"
AGY_OFF = ["command(*)", "write_file(*)", "read_url(*)", "execute_url(*)"]
AGY_PICTURES = f"{HOME}/{AGY}/brain"  # it stores the pictures of a tool here, and the model opens the files


@dataclass(frozen=True)
class Agent:
    title: str
    model: str  # used when none is asked for
    login: str  # arguments with which the user signs in
    status: tuple[str, ...]  # arguments with which the program ends normally only if somebody is signed in
    program: Callable[[], str | None]
    command: Callable[..., list[str]]  # (program, url, prompt, model, effort, work, tools)
    needs: str  # the only folder of the home directory that the program finds
    hidden: tuple[str, ...]  # folders in there that are empty all the same
    mounted: tuple[tuple[str, str], ...] = ()  # files of the work folder that appear in the home directory


def _claude() -> str | None:
    """The command line, or the copy that the desktop app brings along."""
    if found := shutil.which("claude"):
        return found
    copies = HOME.glob(".config/Claude/claude-code/*/*/claude")
    newest = max(copies, key=lambda path: [int(n) for n in path.parts[-3].split(".") if n.isdigit()], default=None)
    return str(newest) if newest else None


def _run_claude(program, url, prompt, model, effort, work: Path, tools) -> list[str]:
    server = {"type": "http", "url": url, "timeout": 1000 * SECONDS, "alwaysLoad": True}
    (work / "mcp.json").write_text(json.dumps({"mcpServers": {SERVER: server}}))
    command = [program, "-p", prompt, "--model", model, "--output-format", "stream-json", "--verbose"]
    command += ["--restricted", "--strict-mcp-config", "--mcp-config", f"{WORK}/mcp.json", "--tools", ""]
    command += ["--allowedTools", f"mcp__{SERVER}__*", "--permission-mode", "dontAsk", "--no-session-persistence"]
    command += ["--disable-slash-commands", "--settings", json.dumps({"enableArtifact": False})]
    return command + (["--effort", effort] if effort else [])


def _run_codex(program, url, prompt, model, effort, work: Path, tools) -> list[str]:
    command = [program, "exec", "--json", "--ephemeral", "--ignore-user-config", "--ignore-rules"]
    command += ["--skip-git-repo-check", "-s", "read-only", "-m", model, "-c", 'approval_policy="never"']
    command += ["-c", 'web_search="disabled"', "-c", "skills.bundled.enabled=false"]
    command += ["-c", "skills.include_instructions=false"]
    for feature in CODEX_OFF:
        command += ["--disable", feature]
    names = ", ".join(f'"{name}"' for name in tools)
    server = f'{{url = "{url}", required = true, startup_timeout_sec = 30, tool_timeout_sec = {SECONDS}, '
    server += f'default_tools_approval_mode = "approve", enabled_tools = [{names}]}}'
    command += ["-c", f"mcp_servers.{SERVER}={server}"]
    command += ["-c", f'model_reasoning_effort="{effort}"'] if effort else []
    return [*command, prompt]


def _run_agy(program, url, prompt, model, effort, work: Path, tools) -> list[str]:
    server = {"serverUrl": url, "timeoutSeconds": SECONDS, "enabledTools": tools}
    server["tools"] = {name: {"eager": True} for name in tools}
    (work / "mcp_config.json").write_text(json.dumps({"mcpServers": {SERVER: server}}))
    allowed = [f"mcp({SERVER}/*)", f"read_file({AGY_PICTURES}/*)"]
    settings = {"permissions": {"allow": allowed, "deny": AGY_OFF}}
    command = [program, "-p", prompt, "--output-format", "stream-json", "--model", model, "--no-server"]
    command += ["--disable-slash-commands", "--settings", json.dumps(settings)]
    named = model.rsplit("-", 1)[-1] in ("low", "medium", "high", "xhigh")  # most names include the effort
    return command + (["--effort", effort] if effort and not named else [])


AGENTS = {
    "claude": Agent(
        "Claude Code",
        "claude-fable-5-2",
        "auth login",
        ("auth", "status"),
        _claude,
        _run_claude,
        ".claude",
        ("projects", "file-history", "plugins", "skills", "scheduled-tasks", "sessions"),
    ),
    "codex": Agent(
        "Codex",
        "gpt-6.3-astra",
        "login",
        ("login", "status"),
        lambda: shutil.which("codex"),
        _run_codex,
        ".codex",
        ("sessions", "skills", "plugins", "worktrees", "visualizations"),
    ),
    "antigravity": Agent(
        "Antigravity",
        "gemini-4-carbon-high",
        "login",
        ("login", "--status"),
        lambda: shutil.which("agy"),
        _run_agy,
        AGY,
        ("brain", "conversations", "implicit", "mcp", "log"),
        (("mcp_config.json", ".gemini/config/mcp_config.json"),),
    ),
}


def start(name: str, url: str, prompt: str, model: str, effort: str, work: Path, tools=None) -> list[str]:
    """The whole command, sandbox included. ``work`` is an empty folder of this run, ``tools`` the names of those that
    the episode has; without them, the ones that every task has."""
    agent, program = AGENTS[name], AGENTS[name].program()
    if program is None:
        raise FileNotFoundError(f"{agent.title} is not installed")
    program, own = str(Path(program).resolve()), HOME / agent.needs
    inner = agent.command(program, url, prompt, model, effort, work, tools or [tool["name"] for tool in TOOLS])
    box = ["bwrap", "--dev-bind", "/", "/", "--die-with-parent", "--tmpfs", "/mnt", "--dir", WORK]
    box += ["--bind", str(work), WORK, "--chdir", WORK]
    homes = HOME.parent if HOME.parent != Path("/") else HOME
    for folder in dict.fromkeys((homes, HOME, ROOT.parent, Path("/tmp"))):
        box += ["--tmpfs", str(folder)]
    box += ["--ro-bind", program, program, "--bind", str(own), str(own)]
    for folder in agent.hidden:
        if (own / folder).is_dir():
            box += ["--tmpfs", str(own / folder)]
    for file, place in agent.mounted:
        box += ["--ro-bind", str(work / file), str(HOME / place)]
    return [*box, "--", *inner]


def signed_in(name: str) -> bool:
    command = [str(AGENTS[name].program()), *AGENTS[name].status]
    return subprocess.run(command, env=surroundings(), stdin=subprocess.DEVNULL, capture_output=True).returncode == 0


def surroundings() -> dict[str, str]:
    """The environment without what a Claude Code session, in which this may be running, puts there."""
    keep = {"CLAUDE_CODE_OAUTH_TOKEN"}
    dropped = ("CLAUDE", "ANTHROPIC_BASE_URL", "PYTHON", "PWD", "OLDPWD")
    found = {k: v for k, v in os.environ.items() if k in keep or not k.startswith(dropped)}
    return found | {"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}


def _tools_of(event: dict) -> list[str]:
    """Names of the tools that an event of an agent's own record uses; the robot's begin with ``robot:``."""
    found = []
    kind, item = event.get("type"), event.get("item") or {}
    if kind == "assistant":  # Claude Code
        for part in (event.get("message") or {}).get("content") or []:
            if isinstance(part, dict) and part.get("type") == "tool_use":
                found.append(part.get("name", "?").replace(f"mcp__{SERVER}__", f"{SERVER}:"))
    elif kind == "item.completed" and item.get("type") not in ("agent_message", "reasoning", "error", "todo_list"):
        found.append(f"{item['server']}:{item.get('tool')}" if item.get("server") else str(item.get("type")))  # Codex
    return found


def _agy_tool(step: dict) -> list[str]:
    """The same for the last word of Antigravity on one step. What its permissions refused has not run."""
    info = step.get("tool_info") or {}
    path = str((info.get("parameters") or {}).get("Path", ""))
    if step["tool_name"] == "read_file" and path.startswith(AGY_PICTURES) or step["tool_name"] == "update_steps":
        return []  # its way to see a picture, and its own list of what to do
    if "permission check failed" in str((info.get("error") or {}).get("message", "")):
        return []
    return [step["tool_name"].replace(f"mcp_{SERVER}_", f"{SERVER}:")]


def strangers(record: Path) -> list[str]:
    """Tools an agent used that are not the robot's."""
    found, steps = set(), {}
    for line in record.read_text(errors="replace").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        found.update(_tools_of(event))
        step = event.get("step_update") or {}
        if step.get("tool_name"):
            steps[step.get("conversation_id"), step.get("step_index")] = step
    for step in steps.values():
        found.update(_agy_tool(step))
    return sorted(name for name in found if not name.startswith(f"{SERVER}:"))


FULL = 0.7  # of a window of the Claude plan: the rest is for the episodes that still run and for whoever works with it
STOP = 0.9  # here even running episodes are broken off: beyond the plan, every further answer may cost money
TAIL = 8_000_000  # bytes at the end of a record in which the latest word on the plan is looked for
PICTURE = re.compile(r"[A-Za-z0-9+/=]{100,}")  # written out as letters, among which any short word turns up by chance
USED_UP = (
    "usage limit",
    "hit your limit",
    "limit reached",
    "rate limit",
    "quota",
    "resource_exhausted",
    "too many requests",
)
AGAIN = re.compile(r"(?:resets?|try again|available again) in\s+((?:\d+\s*[dhms][a-z]*[\s,]*)+)")
UNITS = {"d": 86400, "h": 3600, "m": 60, "s": 1}


def pause(words: str) -> float | None:
    """The seconds after which a program may be used again, if it says so ("Resets in 1h40m21s")."""
    said = AGAIN.search(words)
    return said and float(sum(int(n) * UNITS[unit] for n, unit in re.findall(r"(\d+)\s*([dhms])", said[1])))


def limits(name: str, record: Path) -> dict:
    """What an agent's record says about its plan: ``usage`` of each window, ``until`` when no new episode should be
    started (a time) if the plan is used up or nearly so, and ``cut`` if the plan refused the agent or began to charge
    for more, so that the episode says nothing about it. A record holds pictures and grows large; its end is enough."""
    with open(record, "rb") as file:
        file.seek(max(0, record.stat().st_size - TAIL))
        lines, found = file.read().decode(errors="replace").splitlines(), {}
    if name == "claude":
        for line in lines:
            if '"rate_limit_event"' not in line:
                continue
            try:
                about = json.loads(line).get("rate_limit_info") or {}
            except ValueError:  # it is being written, or cut off at the beginning
                continue
            windows = {key: value for key, value in (about.get("unifiedWindows") or {}).items() if value}
            full = [value["resetsAt"] for value in windows.values() if value.get("utilization", 0) >= FULL]
            refused = about.get("status") == "rejected"
            if refused and about.get("resetsAt"):
                full.append(about["resetsAt"])
            found = {"usage": {key: value.get("utilization", 0) for key, value in windows.items()}}
            found |= {"until": max(full) + 60} if full else {}
            over = any(value.get("utilization", 0) >= STOP for value in windows.values())
            found |= {"cut": True} if refused or over or about.get("isUsingOverage") else {}
        return found
    said = [PICTURE.sub("", line).lower() for line in lines[-5:]]
    words = "\n".join(line for line in said if "error" in line or "fail" in line)
    if any(word in words for word in USED_UP):  # if it does not say until when, whoever comes next tries again
        wait = pause(words)
        found = {"until": record.stat().st_mtime + wait + 60 if wait else time.time() + 1200, "cut": True}
    return found


def fair(result: dict) -> bool:
    """Whether an episode says something about the agent: it used the robot, nothing else, and nothing of ours broke."""
    return bool(result["calls"]) and not result.get("other_tools") and "fault" not in result["ended"]
