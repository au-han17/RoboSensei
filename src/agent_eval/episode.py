"""One episode: the calls of an agent, carried out one after the other, each written down with its answer."""

from __future__ import annotations

from collections.abc import Callable
import json
from pathlib import Path
import re
import time

from src.agent_eval.robot import CAMERAS, OVER, Refused, Robot
from src.agent_eval.server import Server
from task.RoboDojo.next_gen.pilots.world import Over

GAUGE = "Water for the script: "
FREE = ("pixel_to_point",)  # arithmetic that a policy would do in its head
LATE = "out of time"
BACK = 15.0  # seconds in which the arms, and nothing else, may still move once the time is up
ASKS = 60.0  # seconds that an agent has to ask for it
TIME_IS_UP = (
    f"The time is up, and the scene counts as it is now. Only go_home still works, once and for {BACK:.0f} s, to bring"
    " your arms back."
)


class Clock:
    """The time limit that an instruction sets. It counts what the agent thinks and what the robot moves, and leaves out
    what the simulator takes to compute. ``moved()`` tells how many seconds the robot has moved or waited so far.

    It starts when the agent's program fetches the list of tools, since the model gets its instruction right after that.
    If a person connects the program and hands over the instruction ``by_hand``, it starts with the first call.
    """

    def __init__(self, limit: float, moved: Callable[[], float], by_hand: bool = False):
        self.limit, self.moved, self.by_hand = limit, moved, by_hand
        self.thought, self.since = 0.0, None  # seconds of thinking up to the last call, and since when it thinks now

    def think(self, since: float) -> None:
        self.since = since

    def called(self, at: float) -> None:
        self.thought, self.since = self.thought + max(0.0, at - self.since), None

    def left(self) -> float:
        now = 0.0 if self.since is None else max(0.0, time.time() - self.since)
        return self.limit - self.thought - now - self.moved()

    def __str__(self) -> str:
        parts = f"your thinking took {self.thought:.0f} s, the robot's movements {self.moved():.0f} s"
        return f"time left: {max(0.0, self.left()):.0f} of {self.limit:.0f} s; {parts}"


def robot_seconds(robot: Robot) -> float | None:
    """How long the robot has moved or waited so far, over all attempts; None if its time is over."""
    try:
        return round(robot.senses.clock()[0], 1)
    except Over:
        return None


def attend(
    server: Server, robot: Robot, folder: Path, most_calls: int, gauge=None, clock: Clock | None = None, along=None
) -> dict:
    """Serve the open episode until it ends. Returns why it ended, the agent's report and the number of calls.

    ``most_calls`` leaves out measuring in pictures, of which an agent may do ten times as much. ``calls.jsonl`` and
    ``pictures/`` in ``folder`` hold everything the agent asked, was told and was shown. ``gauge()`` returns how high
    the water stands in each mug; it is for the scripted reference only, which does not look at pictures.

    When the time of the ``clock`` is up, nothing in the scene can be changed any more. Arms that are still out may come
    back: whoever has finished the job in time shall not fail because of the last second.

    ``along`` is what a variant of the task does meanwhile (see ``pilots/variants``). It is told how long the agent has
    thought before a call is carried out, and adds what it did to the entry of the call.
    """
    (folder / "pictures").mkdir(parents=True, exist_ok=True)
    ended, report, count, free, refused, begin = "", "", 0, 0, 0, time.time()
    with open(folder / "calls.jsonl", "w") as log:
        while not ended:
            call = server.next(0.5)
            start = (not (clock and clock.by_hand) and server.listed) or (call and call.asked)
            server.since = server.since or start
            if clock and clock.since is None and start:
                clock.think(start)
            if call is None:
                if server.finish.is_set():
                    ended = "the agent stopped without calling done"
                elif clock and clock.left() <= (0 if robot.home() else -ASKS):
                    ended = LATE
                    server.close()
                continue
            if clock:
                clock.called(call.asked)
            thought, server.since = max(0.0, call.asked - server.since), None
            server.thought += thought
            if along:
                along.thought(thought)
            late = clock is not None and clock.left() <= 0
            count, free = count + 1, free + (call.name in FREE)
            asked, text, pictures, failed = time.time(), "", {}, False
            try:
                if late and (robot.home() or call.name == "done"):
                    ended, report, text = LATE, str(call.arguments.get("report", "")), OVER
                elif late and call.name != "go_home":
                    raise Refused(TIME_IS_UP)
                elif call.name == "done":
                    ended, report, text = "done", str(call.arguments.get("report", "")), OVER
                else:
                    if clock:
                        robot.senses.allow(BACK if late else clock.left())
                    text, pictures = robot.call(call.name, {} if late else call.arguments)
                    if late:
                        ended, text = LATE, OVER
                    elif gauge:
                        text += "\n" + GAUGE + json.dumps(gauge())
            except Refused as error:
                text, failed, refused = str(error), True, refused + 1
            except Over:
                up = clock is not None and clock.left() < 0.1
                if up and not late and not robot.home():  # it ran out during a movement, which stopped there
                    text = TIME_IS_UP
                else:
                    ended, text = LATE if up else "the episode ended", OVER
            except Exception as error:  # a fault of ours, which must not look like one of the agent
                ended, text = f"fault: {type(error).__name__}: {error}", OVER
                raise
            finally:
                if clock and not ended:
                    text += f"\n{clock}"
                names = {}
                for camera, image in pictures.items():
                    names[camera] = f"pictures/{count:03d}_{re.sub('[^a-z0-9]+', '_', camera)}.jpg"
                    (folder / names[camera]).write_bytes(image)
                entry = {"call": count, "at": round(asked - begin, 1), "took": round(time.time() - asked, 1)}
                entry |= {"tool": call.name, "arguments": call.arguments, "answer": text, "refused": failed}
                entry |= {"pictures": names, "robot": robot_seconds(robot)}
                entry["views"] = {name: robot.senses.view(name if name in CAMERAS else "head") for name in names}
                log.write(json.dumps(entry | (along.noted() if along else {})) + "\n")
                log.flush()
                if not ended and (count - free >= most_calls or free >= 10 * most_calls):
                    ended, text = "too many calls", f"{text}\n{OVER}"
                if ended:
                    server.close()
                else:
                    server.since = time.time()
                    if clock:
                        clock.think(server.since)
                call.answer(text, pictures, failed)
    end = {"ended": ended, "report": report, "calls": count, "measured": free, "refused": refused}
    end["thinking_seconds"] = round(clock.thought if clock else server.thought, 1)
    return end | ({"time_limit": clock.limit} if clock else {})
