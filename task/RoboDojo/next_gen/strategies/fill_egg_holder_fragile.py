"""Scripted episodes for fill_egg_holder_fragile (four eggs from the left basket; seat0 and seat1 are the far row)."""

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

EGGS = [f"egg{i}" for i in range(4)]
FAR_FIRST = [0, 1, 2, 3]
NEAR_FIRST = [2, 3, 0, 1]
SET_DOWN = 0.01  # N*s: a 0.3 kg egg arriving at 3 cm/s
DROPPED = 0.42  # N*s: the same egg after falling 10 cm (1.4 m/s)


def _play(compiled, strategy):
    s = Scenario(compiled)
    s.step(4)
    seats = NEAR_FIRST if strategy == "near_first" else FAR_FIRST
    for egg, seat in zip(EGGS, seats, strict=True):
        cup = s.region(f"seat{seat}")  # a seated egg has its centre at the seat frame
        last = egg == EGGS[-1]
        if strategy == "dropped":
            s.carry("left", egg, cup + [0.0, 0.0, 0.10], 12)
            s.pos[egg] = cup
            s.step(1, contacts={(egg, "carton"): DROPPED})
        elif strategy == "early_lid" and last:  # the right hand starts on the lid while the last egg is on its way
            s.reach("right", s.pos["carton"], 6)
            s.grasp("left", egg)
            hold = {("left_gripper", egg): 0.02}
            s.move(
                {egg: cup, "left_ee": cup + [0.0, 0.0, 0.10]}, 20, lift=0.08, contacts=hold, joints={"carton_lid": 0.6}
            )
            s.release(egg, 1)
            s.step(1, contacts={(egg, "carton"): SET_DOWN})
        else:
            s.carry("left", egg, cup, 12, release=False)
            s.release(egg, 1)
            s.step(1, contacts={(egg, "carton"): SET_DOWN})
    s.reach("right", s.pos["carton"], 6)
    s.joint("carton_lid", 1.0, 4 if strategy == "slammed" else 40)
    s.go_home()
    s.step(6)
    return s.build()


def far_row_first(compiled):
    return _play(compiled, "expert")


def near_row_first(compiled):
    return _play(compiled, "near_first")


def dropped_from_ten_centimetres(compiled):
    return _play(compiled, "dropped")


def lid_slammed(compiled):
    return _play(compiled, "slammed")


def lid_started_early(compiled):
    return _play(compiled, "early_lid")


CASES = [
    Case(
        "far_row_first",
        far_row_first,
        "sets each egg down into its seat, far row first, closes the lid over 2 s",
        success=True,
    ),
    Case(
        "near_row_first",
        near_row_first,
        "same careful handling, but fills the near row first and reaches over it; identical final state",
        success=True,
        high=83,
        axes={"plan": (0.0, 0.15), "outcome": (1.0, 1.0)},
    ),
    Case(
        "dropped_from_ten_centimetres",
        dropped_from_ten_centimetres,
        "lets every egg go 10 cm above its seat; identical final state",
        success=True,
        high=83,
        axes={"staging": (0.0, 0.15), "care": (0.4, 0.6), "outcome": (1.0, 1.0)},
    ),
    Case(
        "lid_slammed",
        lid_slammed,
        "careful with the eggs, then shuts the lid in 0.2 s",
        success=True,
        high=99,
        axes={"care": (0.75, 0.9), "outcome": (1.0, 1.0)},
    ),
    Case(
        "lid_started_early",
        lid_started_early,
        "starts closing the lid while the last egg is still on its way; identical final state",
        success=False,
        high=83,
        breaks=("lid_stays_open_until_full",),
        axes={"outcome": (0.4, 0.6)},
    ),
]
