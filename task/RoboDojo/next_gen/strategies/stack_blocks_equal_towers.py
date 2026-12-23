"""Scripted episodes for stack_blocks_equal_towers.

Cubes of 4.0, 3.5, 3.5, 3.0, 3.0, 3.0 cm (block0..block5). The only balanced split is the 4 cm cube
with two 3 cm cubes against both 3.5 cm cubes with the third 3 cm cube: 10 cm each.
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

EDGE = {"block0": 0.04, "block1": 0.035, "block2": 0.035, "block3": 0.03, "block4": 0.03, "block5": 0.03}
BALANCED = [
    ("site0", "block0"),
    ("site1", "block1"),
    ("site0", "block4"),
    ("site1", "block2"),
    ("site0", "block5"),
    ("site1", "block3"),
]
# The same two towers on the opposite pads: four cubes cross the table, two of them over the other pad.
MIRRORED = [
    ("site1", "block0"),
    ("site0", "block1"),
    ("site1", "block4"),
    ("site0", "block2"),
    ("site1", "block5"),
    ("site0", "block3"),
]
# The two largest-looking cubes swapped between the towers: 3.5 + 3 + 3 against 3.5 + 3 + 4, 9.5 and 10.5 cm.
SWAPPED = [
    ("site0", "block4"),
    ("site1", "block2"),
    ("site0", "block5"),
    ("site1", "block3"),
    ("site0", "block1"),
    ("site1", "block0"),
]
ARM = {"site0": "left", "site1": "right"}


def _play(compiled, strategy):
    s = Scenario(compiled)
    s.step(4)
    towers = {"site0": [], "site1": []}

    def put(site, block, aside=0.0, steps=12, lift=0.08):
        """Set ``block`` on top of the tower at ``site``, ``aside`` metres off its centre."""
        height = sum(EDGE[below] for below in towers[site] if below != block)
        goal = s.region(site) + np.array([aside, 0.0, height + EDGE[block] / 2])
        s.carry(ARM[site], block, goal, steps, lift=lift)
        if block not in towers[site]:
            towers[site].append(block)

    plan = {"expert": BALANCED, "crooked": BALANCED, "mirrored": MIRRORED}.get(strategy, SWAPPED)
    for index, (site, block) in enumerate(plan):
        put(site, block, aside=0.02 if strategy == "crooked" and index == 5 else 0.0)
    if strategy == "crooked":  # the last cube sits 2 cm off the tower: lifts it again and seats it properly
        put("site1", "block3", steps=5, lift=0.03)
    elif strategy == "repair":  # notices the 1 cm difference and exchanges the two top cubes
        towers["site0"].remove("block1")
        s.carry("left", "block1", (0.0, 0.05, 0.02), 10)
        towers["site1"].remove("block0")
        put("site0", "block0")
        put("site1", "block1")
    s.go_home()
    s.step(6)
    return s.build()


def balanced_first_time(compiled):
    return _play(compiled, "expert")


def towers_on_the_far_pads(compiled):
    return _play(compiled, "mirrored")


def repairs_the_split(compiled):
    return _play(compiled, "repair")


def crooked_last_cube(compiled):
    return _play(compiled, "crooked")


def unequal_towers(compiled):
    return _play(compiled, "unequal")


CASES = [
    Case(
        "balanced_first_time",
        balanced_first_time,
        "4 + 3 + 3 on one pad, 3.5 + 3.5 + 3 on the other, six placements, every cube centred",
        success=True,
    ),
    Case(
        "towers_on_the_far_pads",
        towers_on_the_far_pads,
        "the same two towers, each built on the pad farther from its cubes; nothing is ever taken off a tower",
        success=True,
        high=99.5,
        axes={"economy": (0.93, 0.97), "staging": (1.0, 1.0), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "repairs_the_split",
        repairs_the_split,
        "builds 9.5 against 10.5 cm, then takes the two top cubes off and exchanges them; same final towers",
        success=True,
        high=95,
        axes={"economy": (0.5, 0.7), "staging": (0.85, 0.93), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "crooked_last_cube",
        crooked_last_cube,
        "right split, but the last cube lands 2 cm off its tower and is picked up and seated again",
        success=True,
        high=96,
        axes={"staging": (0.6, 0.8), "economy": (0.8, 0.9), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "unequal_towers",
        unequal_towers,
        "two straight towers of three cubes each, 9.5 and 10.5 cm, left as they are",
        success=False,
        high=69,
        axes={"outcome": (0.65, 0.78)},
    ),
]
