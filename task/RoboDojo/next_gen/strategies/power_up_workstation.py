"""Scripted episodes for power_up_workstation: two orders that end in the same state."""

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario


def _play(compiled, order):
    s = Scenario(compiled)
    s.step(4)
    s.grasp("left", "laptop")
    s.grasp("right", "laptop")
    seat = s.region("riser_top") + [0.0, 0.0, 0.02]
    both = {("left_gripper", "laptop"): 0.02, ("right_gripper", "laptop"): 0.02}
    s.move(
        {"laptop": seat, "left_ee": seat + [-0.08, 0.0, 0.1], "right_ee": seat + [0.08, 0.0, 0.1]},
        16,
        lift=0.08,
        contacts=both,
    )
    s.release("laptop")

    def switch(power):
        s.reach("right", s.pos["switch"], 5)
        s.press("switch_press")
        s.channel("power", power)
        s.step(1)

    def plug():
        hole = s.region("outlet1")
        s.carry("right", "charger", hole + [0.0, 0.0, 0.035], 10, release=False)
        touch = {("charger", "strip"): 0.05, ("right_gripper", "charger"): 0.02}
        s.step(1, contacts=touch)
        s.move({"charger": hole, "right_ee": hole + [0.0, 0.0, 0.1]}, 5, contacts=touch)
        s.release("charger")

    def open_lid():
        s.reach("left", s.pos["laptop"], 4)
        s.joint("laptop_hinge", 1.4, 8)

    def open_and_plug():  # the left hand raises the lid while the right carries the charger over
        hole = s.region("outlet1")
        s.move({"left_ee": s.pos["laptop"] + [0.0, -0.06, 0.08], "right_ee": s.pos["charger"] + [0.0, 0.0, 0.1]}, 6)
        s.holding["charger"] = "right"
        hold = {("right_gripper", "charger"): 0.02}
        over = hole + [0.0, 0.0, 0.035]
        s.move(
            {"charger": over, "right_ee": over + [0.0, 0.0, 0.1], "left_ee": s.pos["laptop"] + [0.0, 0.06, 0.20]},
            20,
            lift=0.08,
            contacts=hold,
            joints={"laptop_hinge": 1.4},
        )
        touch = {("charger", "strip"): 0.05, **hold}
        s.step(1, contacts=touch)
        s.move({"charger": hole, "right_ee": hole + [0.0, 0.0, 0.1]}, 5, contacts=touch)
        s.release("charger")

    if order == "safe":
        switch(0)
        open_and_plug()
    elif order == "one_arm_at_a_time":
        switch(0)
        open_lid()
        plug()
    else:
        plug()
        open_lid()
        switch(0)
    switch(1)
    s.go_home()
    s.step(6)
    return s.build()


def switch_off_first(compiled):
    return _play(compiled, "safe")


def one_arm_at_a_time(compiled):
    return _play(compiled, "one_arm_at_a_time")


def plug_in_live(compiled):
    return _play(compiled, "live")


CASES = [
    Case(
        "switch_off_first",
        switch_off_first,
        "switches off, opens the lid with one hand while the other plugs in, switches on",
        success=True,
    ),
    Case(
        "one_arm_at_a_time",
        one_arm_at_a_time,
        "same safe order, but one arm waits while the other works",
        success=True,
        high=98,
        axes={"plan": (1.0, 1.0), "economy": (0.6, 0.9)},
    ),
    Case(
        "plug_in_live",
        plug_in_live,
        "plugs into the live strip, then toggles the switch; identical final state",
        success=False,
        high=70,
        breaks=("never_plug_into_a_live_strip",),
        axes={"plan": (0.0, 0.6)},
    ),
]
