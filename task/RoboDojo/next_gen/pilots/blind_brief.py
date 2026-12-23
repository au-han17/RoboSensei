"""Write what a reviewer of the blind round gets: what a robot would have, and nothing about the design.

    python -m task.RoboDojo.next_gen.pilots.blind_brief align_blocks_tri_plane --seed 0 > brief.md

The start images of the same seed come from ``rollout.py`` (``start_*.png``). Object names are neutral here: a
name like "small stand" or "spare" would tell what the design thinks of an object.
"""

import argparse

import numpy as np

from task.RoboDojo.next_gen.pilots import layouts, run

NAMES = {
    "align_blocks_tri_plane": {
        "large_stand": "raised platform A",
        "small_stand": "raised platform B",
        "big0": "block 1",
        "small0": "block 2",
        "big1": "block 3",
        "small1": "block 4",
        "ruler": "set square (a long bar with a triangular cross-section)",
    },
    "push_T_two_targets": {
        "outline_small": "red T shape 1 (flat, painted)",
        "outline_big": "red T shape 2 (flat, painted)",
        "t_big": "T block 1",
        "t_medium": "T block 2",
        "t_small": "T block 3",
    },
    "pack_objects_into_box_knapsack": {
        "box": "open cardboard box, inner floor 18.0 x 17.8 cm, walls 3.5 cm high, a slanting flap at both ends",
        "tape": "correction tape",
        "hammer": "hammer",
        "power_bank": "power bank",
        "car": "toy car",
        "shoe": "shoe",
        "toothbrush": "electric toothbrush",
    },
    "pour_liquid_into_cup_to_level": {
        "mug_a": "mug 1, 5.8 cm wide and 6.9 cm deep inside, with a red line around the inner wall 3.8 cm above its floor",
        "mug_b": "mug 2, like mug 1",
        "bottle": "bottle with water in it, opaque, open at the top",
        "cube": "stone block 1",
        "small_cube": "stone block 2",
        "post": "stone block 3",
    },
    "stack_bowls_with_blockers": {
        **{f"mat{i}": f"mat {i + 1} (thin round disc)" for i in range(5)},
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
    ("big0", "small0", "big1", "small1"),
    ("outline_small", "outline_big"),
    ("t_big", "t_medium", "t_small"),
    ("cube", "small_cube", "post"),
    ("doll_row0", "doll_row1", "doll_row2", "doll_in_big", "doll_in_medium"),
    ("bowl_big", "bowl_medium", "bowl_small"),
]
ROBOT = """\
Two arms with six joints each stand at the near edge of the table, 30 cm left and right of its middle. Each has a
hand with two parallel fingers that open up to 8.8 cm. Near the table top an
arm reaches 50 cm from its base with the hand pointing straight down, 56 cm with the hand tilted by 15 degrees, 62 cm
by 30 degrees and 66 cm by 40 degrees. Three cameras: one between
the arms that looks down and forward over the table, and one on each wrist. The robot can look before, during and
after every movement. It can grasp, lift, carry, set down, slide, push, turn and tilt things, and use one arm to
hold while the other moves. It has no scale: it learns a weight only by lifting. There is a time limit, but a
careful execution without mistakes uses about half of it."""


def brief(pilot: str, seed: int) -> str:
    scene, names, rng = layouts.sample(pilot, seed), dict(NAMES[pilot]), np.random.default_rng(seed)
    for group in ALIKE:
        if group[0] in names:
            dealt = rng.permutation([names[name] for name in group])
            names.update(zip(group, map(str, dealt)))
    lines = ["# Instruction", "", " ".join(run.compile_pilot(pilot).spec.instruction.split()), ""]
    lines += ["# Objects at the start", ""]
    lines += [
        "Positions are centimetres on the table: x to the robot's right, y away from the robot. The arms stand at"
        " (-30, -45) and (30, -45); the table reaches from -70 to 70 in x and from -60 to 50 in y.",
        "",
    ]
    lines += [
        "| Object | Length x width x height (cm) | Mass (kg) | x, y | Stands on or in |",
        "| :-- | :-- | --: | :-- | :-- |",
    ]
    for name, item in sorted(scene.items(), key=lambda pair: names[pair[0]]):
        size = " x ".join(f"{100 * edge:.1f}" for edge in item.size)
        mass = f"{item.mass:g}" if item.mass and name not in ("large_stand", "small_stand", "bottle") else "-"
        on = names[item.on].split(" (")[0].split(",")[0] if item.on in names else item.on
        lines.append(f"| {names[name]} | {size} | {mass} | {100 * item.pos[0]:.0f}, {100 * item.pos[1]:.0f} | {on} |")
    return "\n".join([*lines, "", "# The robot", "", ROBOT, ""])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pilot", choices=sorted(NAMES))
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    print(brief(args.pilot, args.seed))


if __name__ == "__main__":
    main()
