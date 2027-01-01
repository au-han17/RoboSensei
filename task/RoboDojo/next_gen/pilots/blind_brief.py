"""Write what a reviewer of the blind round gets: what a robot would have, and nothing about the design.

    python -m task.RoboDojo.next_gen.pilots.blind_brief align_blocks_tri_plane --seed 0 > brief.md

The start images of the same seed come from ``look.py``. Object names are neutral here: a
name like "small stand" or "spare" would tell what the design thinks of an object.
"""

import argparse

import numpy as np

from task.RoboDojo.next_gen.pilots import layouts, run

ROBOT = """\
Two arms with six joints each stand at the near edge of the table, 30 cm left and right of its middle. Each has a
hand with two parallel fingers that open up to 8.8 cm. Near the table top an
arm reaches 50 cm from its base with the hand pointing straight down, 56 cm with the hand tilted by 15 degrees, 62 cm
by 30 degrees, 69 cm by 45 degrees and 77 cm with the hand level. Three cameras: one between
the arms that looks down and forward over the table, and one on each wrist. The robot can look before, during and
after every movement. It can grasp, lift, carry, set down, slide, push, turn and tilt things, use one arm to
hold while the other moves, and pass a thing from one hand to the other. It has no scale: it learns a weight only by
lifting."""
TIME = "There is a time limit, but a careful execution without mistakes uses at most a quarter of it."
FIVE_MINUTES = """\
The clock runs while the robot thinks and while it moves. It takes about ten seconds to fetch one thing and lay it down."""
RESET = """\
If the robot asks for its reset, everything, liquid included, goes back to where it was at the start and the time starts
again. The robot remembers what it did and saw."""


def brief(pilot: str, seed: int) -> str:
    scene, names, rng = layouts.sample(pilot, seed), dict(layouts.part(pilot).NEUTRAL), np.random.default_rng(seed)
    for group in layouts.part(pilot).ALIKE:
        dealt = rng.permutation([names[name] for name in group])
        names.update(zip(group, map(str, dealt)))
    params = layouts.episode_params(scene)
    if "line" in params:
        inside = {"width": 200 * layouts.MUG_RADIUS, "depth": 100 * layouts.MUG_DEPTH}
        names["mug_a"] = names["mug_a"].format(line=100 * params["line"], **inside)
    if pilot == "pack_objects_into_box_knapsack":
        along, across = layouts.BOX_FLOOR
        names["box"] = names["box"].format(along=100 * along, across=100 * across)
    own = getattr(layouts.part(pilot), "instruction", None)  # of a task whose sentence differs from scene to scene
    lines = ["# Instruction", "", own(scene) if own else run.compile_pilot(pilot).spec.instruction, ""]
    lines += ["# Objects at the start", ""]
    lines += [
        "The robot does not get this list, only the instruction and its cameras. It is here because you cannot measure in"
        " a picture what a robot could that moves its cameras.",
        "",
    ]
    lines += [
        "Positions are centimetres on the table: x to the robot's right, y away from the robot. The arms stand at"
        " (-30, -45) and (30, -45); the table reaches from -70 to 70 in x and from -60 to 50 in y.",
        "",
    ]
    table = getattr(layouts.part(pilot), "in_a_brief", None)  # a list of a task's own
    if table:
        lines += table(scene, names)
    else:
        lines += ["| Object | Length x width x height (cm) | Mass (kg) | x, y | Stands on or in |"]
        lines += ["| :-- | :-- | --: | :-- | :-- |"]
    for name, item in [] if table else sorted(scene.items(), key=lambda pair: names[pair[0]]):
        size = " x ".join(f"{100 * edge:.1f}" for edge in item.size)
        mass = f"{item.mass:.3g}" if item.mass and name not in ("large_stand", "small_stand", "bottle") else "-"
        on = names[item.on].split(" (")[0] if item.on in names else item.on
        lines.append(
            f"| {names[name]} | {size} | {mass} | {round(100 * item.pos[0])}, {round(100 * item.pos[1])} | {on} |"
        )
    more = [FIVE_MINUTES if pilot == "pack_objects_into_box_knapsack" else TIME]
    more += ["", RESET] if "bottle" in scene else []
    return "\n".join([*lines, "", "# The robot", "", ROBOT, *more, ""])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pilot", choices=layouts.PILOTS)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    print(brief(args.pilot, args.seed))


if __name__ == "__main__":
    main()
