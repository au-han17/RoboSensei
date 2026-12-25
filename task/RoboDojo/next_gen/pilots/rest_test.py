"""Does an episode end three seconds after both hands have come to rest, and not while one still moves?

    OMNI_KIT_ACCEPT_EULA=YES ~/anaconda3/envs/dojo6/bin/python -m task.RoboDojo.next_gen.pilots.rest_test

Plays the best plan of push T, which passes when the hands are home. In one episode the hands then keep still; in the
other the right hand goes up and down by 4 cm for five seconds first, as if to look or to nudge.
"""

import json
import os
from pathlib import Path
import sys

PILOT, SEED, FOLDER = "push_T_two_targets", 1, "rollouts/rest_test"


def inside() -> None:
    from task.RoboDojo.next_gen.pilots import kit, layouts
    from task.RoboDojo.next_gen.pilots.dry import acts_of
    from task.RoboDojo.next_gen.pilots.moves import Hands
    from task.RoboDojo.next_gen.pilots.world import Over, Simulator

    def play(env, index: int) -> None:
        case = kit.EPISODES[index]
        env.locate(0)
        env.run_reward()
        world, clock = Simulator(env, 0), env.recorders[0]
        hands = Hands(world)
        acts_of(PILOT)["right_blocks"](hands, layouts.sample(PILOT, SEED))
        result = {"case": case, "passed_when_home": bool(clock.scorecard().success)}
        result["clock_over_commands"] = round(clock.seconds / (0.04 * world.actions), 3)  # a command lasts 0.04 s
        begin = clock.seconds
        try:
            if case == "moves":
                place, _ = hands.tip("right")
                while clock.seconds - begin < 5.0:
                    hands.line("right", place + (0, 0, 0.04))
                    hands.line("right", place)
                hands.home("right")
                result["moved_for_seconds"] = round(clock.seconds - begin, 2)
                begin = clock.seconds
            hands.wait(6.0)
            result["ended"] = False
        except Over:
            result["ended"] = True
        result["seconds_until_the_end"] = round(clock.seconds - begin, 2)
        (Path(kit.args.out) / f"{case}.json").write_text(json.dumps(result))
        print("[rollout]", json.dumps(result), flush=True)

    kit.run(play, [SEED] * len(kit.EPISODES))


def main() -> int:
    from contrib.isaacsim61.parity.run import ROOT, launch

    out, cases = ROOT / FOLDER, ("rests", "moves")
    out.mkdir(parents=True, exist_ok=True)
    for case in cases:
        (out / f"{case}.json").unlink(missing_ok=True)
    arguments = ["--task", PILOT, "--episodes", ",".join(cases), "--out", str(out)]
    launch("6.1", Path(__file__), arguments, out / "log.txt", 900, run_id="rest-test")
    good = True
    for case in cases:
        path = out / f"{case}.json"
        found = json.loads(path.read_text()) if path.exists() else {}
        # The rule looks at every fifth command, 0.2 s apart; the hands may still settle for a moment.
        fine = found.get("ended", False) and 2.5 <= found["seconds_until_the_end"] <= 4.0
        good &= fine and (case == "rests" or "moved_for_seconds" in found)
        print(f"{'ok  ' if fine else 'FAIL'} {found or f'no result for {case}'}")
    return int(not good)


if __name__ == "__main__":
    if "--episodes" in sys.argv:
        inside()
    elif os.environ.get("OMNI_KIT_ACCEPT_EULA") != "YES":
        sys.exit("Isaac Sim needs OMNI_KIT_ACCEPT_EULA=YES, which accepts NVIDIA's licence.")
    else:
        sys.exit(main())
