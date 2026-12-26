"""One episode: the calls of an agent, carried out one after the other, each written down with its answer."""

from __future__ import annotations

import json
from pathlib import Path
import time

from src.agent_eval.robot import OVER, Refused, Robot
from src.agent_eval.server import Server
from task.RoboDojo.next_gen.pilots.world import Over

GAUGE = "Water for the script: "
FREE = ("pixel_to_point",)  # arithmetic that a policy would do in its head


def attend(server: Server, robot: Robot, folder: Path, most_calls: int, gauge=None) -> dict:
    """Serve the open episode until it ends. Returns why it ended, the agent's report and the number of calls.

    ``most_calls`` leaves out measuring in pictures, of which an agent may do ten times as much. ``calls.jsonl`` and
    ``pictures/`` in ``folder`` hold everything the agent asked, was told and was shown. ``gauge()`` returns how high
    the water stands in each mug; it is for the scripted reference only, which does not look at pictures.
    """
    (folder / "pictures").mkdir(parents=True, exist_ok=True)
    ended, report, count, free, refused, begin = "", "", 0, 0, 0, time.time()
    with open(folder / "calls.jsonl", "w") as log:
        while not ended:
            call = server.next(0.5)
            if call is None:
                ended = "the agent stopped without calling done" if server.finish.is_set() else ""
                continue
            count, free = count + 1, free + (call.name in FREE)
            asked, text, pictures, failed = time.time(), "", {}, False
            try:
                if call.name == "done":
                    ended, report, text = "done", str(call.arguments.get("report", "")), OVER
                else:
                    text, pictures = robot.call(call.name, call.arguments)
                    if gauge:
                        text += "\n" + GAUGE + json.dumps(gauge())
            except Refused as error:
                text, failed, refused = str(error), True, refused + 1
            except Over:
                ended, text = "the episode ended", OVER
            except Exception as error:  # a fault of ours, which must not look like one of the agent
                ended, text = f"fault: {type(error).__name__}: {error}", OVER
                raise
            finally:
                names = {}
                for camera, image in pictures.items():
                    names[camera] = f"pictures/{count:03d}_{camera}.jpg"
                    (folder / names[camera]).write_bytes(image)
                entry = {"call": count, "at": round(asked - begin, 1), "took": round(time.time() - asked, 1)}
                entry |= {"tool": call.name, "arguments": call.arguments, "answer": text, "refused": failed}
                log.write(json.dumps(entry | {"pictures": names}) + "\n")
                log.flush()
                if not ended and (count - free >= most_calls or free >= 10 * most_calls):
                    ended, text = "too many calls", f"{text}\n{OVER}"
                if ended:
                    server.close()
                call.answer(text, pictures, failed)
    return {"ended": ended, "report": report, "calls": count, "measured": free, "refused": refused}
