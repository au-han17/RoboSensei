"""Write what a reviewer of the blind round gets: what a robot would have, and nothing about the design.

    python -m task.RoboDojo.next_gen.pilots.blind_brief align_blocks_tri_plane --seed 0 > brief.md

The start images of the same seed come from ``look.py``. Object names are neutral here: a
name like "small stand" or "spare" would tell what the design thinks of an object.
"""

import argparse

import numpy as np

from task.RoboDojo.next_gen.pilots import layouts, run

NAMES = {
    "align_blocks_tri_plane": {
        "large_stand": "stand 1 (solid, an ellipse seen from above, fixed to the table; the size is that of its flat top, and its height)",
        "small_stand": "stand 2 (solid, an ellipse seen from above, fixed to the table; the size is that of its flat top, and its height)",
        "big0": "block 1",
        "small0": "block 2",
        "big1": "block 3",
        "small1": "block 4",
        "ruler": "ruler (a long bar with a triangular cross-section)",
    },
    "push_T_two_targets": {
        "outline_small": "red T shape 1 (flat, painted)",
        "outline_big": "red T shape 2 (flat, painted)",
        "t_big": "T block 1",
        "t_medium": "T block 2",
        "t_small": "T block 3",
    },
    "pack_objects_into_box_knapsack": {
        "box": "open cardboard box (inner floor {across:.1f} cm from left to right and {along:.1f} cm from front to back, walls 7.8 cm high; in front and behind a flap that leans outward)",
        "tape": "correction tape",
        "hammer": "hammer (handle 14.0 x 2.0 cm and 1.4 cm high, head 2.8 x 6.9 cm)",
        "power_bank": "power bank",
        "car": "toy car",
        "shoe": "shoe",
        "toothbrush": "electric toothbrush (handle 14.5 cm long and 2.6 cm thick, neck and head 7.3 cm long and 1.1 cm thick)",
    },
    "pour_liquid_into_cup_to_level": {
        "mug_a": "mug 1 ({width:.1f} cm wide and {depth:.1f} cm deep inside, with a red line around the inner wall {line:.1f} cm above its floor)",
        "mug_b": "mug 2 (like mug 1)",
        "bottle": "bottle (opaque, open at the top, with liquid in it)",
        "block_small_1": "block 1 (stone)",
        "block_small_2": "block 2 (stone)",
        "block_big": "block 3 (stone)",
    },
    "stack_bowls_with_blockers": {
        **{f"mat{i}": f"mat {i + 1} (thin, fixed to the table)" for i in range(5)},
        "doll_row0": "doll a",
        "doll_row1": "doll b",
        "doll_row2": "doll c",
        "doll_in_big": "doll d",
        "doll_in_medium": "doll e",
        "bowl_big": "bowl p",
        "bowl_medium": "bowl q",
        "bowl_small": "bowl r",
    },
}
# Names that say nothing by themselves are dealt out anew for every scene: a fixed order could give an order away.
ALIKE = [
    ("large_stand", "small_stand"),
    ("big0", "small0", "big1", "small1"),
    ("outline_small", "outline_big"),
    ("t_big", "t_medium", "t_small"),
    ("block_small_1", "block_small_2", "block_big"),
    ("doll_row0", "doll_row1", "doll_row2", "doll_in_big", "doll_in_medium"),
    ("bowl_big", "bowl_medium", "bowl_small"),
]
ROBOT = """\
Two arms with six joints each stand at the near edge of the table, 30 cm left and right of its middle. Each has a
hand with two parallel fingers that open up to 8.8 cm. Near the table top an
arm reaches 50 cm from its base with the hand pointing straight down, 56 cm with the hand tilted by 15 degrees, 62 cm
by 30 degrees, 69 cm by 45 degrees and 77 cm with the hand level. Three cameras: one between
the arms that looks down and forward over the table, and one on each wrist. The robot can look before, during and
after every movement. It can grasp, lift, carry, set down, slide, push, turn and tilt things, use one arm to
hold while the other moves, and pass a thing from one hand to the other. It has no scale: it learns a weight only by
lifting."""
TIME = "There is a time limit, but a careful execution without mistakes uses about half of it."
FIVE_MINUTES = """\
The clock runs while the robot thinks and while it moves. It takes about ten seconds to fetch one thing and lay it down."""
RESET = """\
If the robot asks for its reset, everything, liquid included, goes back to where it was at the start and the time starts
again. The robot remembers what it did and saw."""


def brief(pilot: str, seed: int) -> str:
    scene, names, rng = layouts.sample(pilot, seed), dict(NAMES[pilot]), np.random.default_rng(seed)
    for group in ALIKE:
        if group[0] in names:
            dealt = rng.permutation([names[name] for name in group])
            names.update(zip(group, map(str, dealt)))
    params = layouts.episode_params(scene)
    if "line" in params:
        inside = {"width": 200 * layouts.MUG_RADIUS, "depth": 100 * layouts.MUG_DEPTH}
        names["mug_a"] = names["mug_a"].format(line=100 * params["line"], **inside)
    if pilot == "pack_objects_into_box_knapsack":
        along, across = layouts.BOX_FLOOR
        names["box"] = names["box"].format(along=100 * along, across=100 * across)
    lines = ["# Instruction", "", run.compile_pilot(pilot).spec.instruction, ""]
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
    area = "Area (cm2) | " if pilot == "push_T_two_targets" else ""
    lines += [
        f"| Object | Length x width x height (cm) | {area}Mass (kg) | x, y | Stands on or in |",
        f"| :-- | :-- | {'--: | ' if area else ''}--: | :-- | :-- |",
    ]
    for name, item in sorted(scene.items(), key=lambda pair: names[pair[0]]):
        size = " x ".join(f"{100 * edge:.1f}" for edge in item.size)
        mass = f"{item.mass:.3g}" if item.mass and name not in ("large_stand", "small_stand", "bottle") else "-"
        on = names[item.on].split(" (")[0] if item.on in names else item.on
        if area:
            mass = f"{1e4 * layouts.flat_area(layouts.rectangles(item)):.0f} | {mass}"
        lines.append(
            f"| {names[name]} | {size} | {mass} | {round(100 * item.pos[0])}, {round(100 * item.pos[1])} | {on} |"
        )
    more = [FIVE_MINUTES if pilot == "pack_objects_into_box_knapsack" else TIME]
    more += ["", RESET] if "bottle" in scene else []
    return "\n".join([*lines, "", "# The robot", "", ROBOT, *more, ""])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pilot", choices=sorted(NAMES))
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    print(brief(args.pilot, args.seed))


if __name__ == "__main__":
    main()
