"""Built-in checks of the process-evaluation framework.

Run them either way::

    python -m kata selfcheck
    python -m pytest kata/selfcheck.py

Nothing here starts Isaac Sim: specs are compiled and scored on synthetic and scripted episodes.
The checks cover the exact solvers behind the decision oracles, the properties every spec must
have (it compiles from existing assets, an idle episode earns nothing, the dense reward sums to
the final score), and the scripted strategies with their stated expectations.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
import copy
from functools import cache
import math
from pathlib import Path
import sys
import tempfile
import time
import traceback

import numpy as np

from kata import demo, geometry as geo, solvers, strategies
from kata.catalog import render_catalog, render_vocabulary
from kata.cli import SPEC_ROOT, compile_all, coverage, spec_paths
from kata.compiler import CompiledSpec, compile_spec
from kata.errors import SpecError, TraceError
from kata.geometry import quat_multiply, quat_rotate
from kata.recorder import ARM_OF_ROBOT, TraceRecorder
from kata.scorecard import dense_reward
from kata.spec import AXES, BASE_TASKS, load_yaml
from kata.synthetic import IDLE_TOLERANCE, Scenario, dry_run, idle_trace, random_trace
from kata.trace import ARM_CODES, Trace, TraceBuilder

EXPECTED_UPGRADES = 42
MIN_COMPOSITES = 12


@cache
def _specs() -> tuple[CompiledSpec, ...]:
    compiled, errors = compile_all(spec_paths())
    assert not errors, "specs that do not compile:\n" + "\n".join(errors)
    return tuple(compiled)


def _spec(spec_id: str) -> CompiledSpec:
    return next(item for item in _specs() if item.id == spec_id)


@cache
def _strategy_results():
    return strategies.run_all(_specs())


def _scripted_cases(per_spec: int | None = None):
    """Every scripted episode as ``(compiled spec, case)``; ``per_spec`` keeps the first few of each spec."""
    for compiled in _specs():
        if strategies.strategy_path(compiled.id).exists():
            for case in strategies.load_cases(compiled.id)[:per_spec]:
                yield compiled, case


def _close(a: float, b: float, tol: float = 1e-9) -> bool:
    return abs(a - b) <= tol


# --------------------------------------------------------------------------------------
# solvers: the "easy to verify" half of each decision


def test_regret_is_normalised_between_optimum_and_reference():
    assert _close(solvers.norm_regret(5.0, 2.0, 8.0), 0.5)
    assert solvers.norm_regret(1.0, 2.0, 8.0) == 0.0  # better than the bound: clipped
    assert solvers.norm_regret(20.0, 2.0, 8.0) == 1.0
    assert solvers.norm_regret(None, 2.0, 8.0) == 1.0  # no decision observed
    # Nothing at stake (reference within 2 % of the optimum): any sensible choice is free.
    assert solvers.norm_regret(10.1, 10.0, 10.1) == 0.0
    assert solvers.norm_regret(10.5, 10.0, 10.1) == 1.0


def test_assignment_is_exact():
    cost, choice = solvers.best_assignment(np.array([[4.0, 1.0, 3.0], [2.0, 0.0, 5.0], [3.0, 2.0, 2.0]]))
    assert _close(cost, 5.0) and choice == [1, 0, 2]
    blocked, choice = solvers.best_assignment(np.array([[math.inf, 1.0], [math.inf, 2.0]]))
    assert math.isinf(blocked) and choice == []
    crowded, _ = solvers.best_assignment(np.ones((3, 2)))
    assert math.isinf(crowded)  # more items than slots


def test_tower_of_hanoi_needs_seven_moves():
    def on_last_peg(count):
        return lambda state: state[0][2] == tuple(range(count))

    three = ((0, 1, 2), (), ())
    assert (
        solvers.stack_distance((three, frozenset()), on_last_peg(3), capacity=(3, 3, 3), sizes=(3, 2, 1), buffer=False)
        == 7
    )
    two = ((0, 1), (), ())
    assert (
        solvers.stack_distance((two, frozenset()), on_last_peg(2), capacity=(2, 2, 2), sizes=(2, 1), buffer=False) == 3
    )


def test_touring_and_its_random_reference():
    xs = np.array([1.0, 2.0, 4.0])
    dist = np.abs(xs[:, None] - xs[None, :])
    length, order = solvers.best_path(list(xs), dist)
    assert _close(length, 4.0) and order == [0, 1, 2]
    assert _close(solvers.random_path_cost(list(xs), dist), 38.0 / 6.0)


def test_two_arm_schedule_of_the_breakfast_jobs():
    durations = [10.0, 20.0, 12.0, 6.0, 8.0]  # load, toast, pour, set plate, serve
    parents = [[], [0], [], [], [1, 3]]
    arms = ["both", "none", "any", "any", "both"]
    assert _close(solvers.list_schedule_makespan([0, 1, 2, 3, 4], durations, parents, arms), 38.0)
    assert _close(solvers.list_schedule_makespan([2, 3, 0, 1, 4], durations, parents, arms), 50.0)  # pouring first
    assert _close(sum(durations), 56.0)  # the serial reference


def test_flow_shop_order_matters():
    assert _close(solvers.flow_shop_makespan([0, 1], [3.0, 1.0], [1.0, 3.0]), 7.0)
    assert _close(solvers.flow_shop_makespan([1, 0], [3.0, 1.0], [1.0, 3.0]), 5.0)


def test_belt_picking_depends_on_the_number_of_arms():
    one = solvers.best_pick_value([0.0, 1.0], [5.0, 3.0], window=2.0, service=4.0, arms=1)
    two = solvers.best_pick_value([0.0, 1.0], [5.0, 3.0], window=2.0, service=4.0, arms=2)
    assert _close(one, 5.0) and _close(two, 8.0)


def test_knapsack_partition_and_change():
    value, chosen = solvers.best_knapsack([3.0, 4.0, 2.0], [4.0, 5.0, 3.0], 5.0)
    assert _close(value, 7.0) and sorted(chosen) == [0, 2]
    assert _close(solvers.best_partition([3, 1, 1, 2, 2, 1]), 0.0)
    assert _close(solvers.best_partition([5, 3, 1]), 1.0)
    assert _close(solvers.best_partition([5, 3, 1], side_a=[0, 1]), 7.0)  # an early commitment costs
    assert _close(solvers.mean_partition((5.0, 3.0, 1.0)), 5.0)  # what a split made without looking leaves
    assert solvers.coin_change_min([1, 3, 4], 6) == 2  # 3 + 3; greedy 4 + 1 + 1 needs three
    assert solvers.coin_change_min([2], 3) is None
    assert solvers.coin_change_min([1, 3, 4], 0) == 0


def test_tic_tac_toe_and_equations():
    assert solvers.ttt_value((0,) * 9, 1) == 0  # perfect play draws
    assert solvers.ttt_value((1, 1, 0, 2, 2, 0, 0, 0, 0), 1) == 1  # the robot completes its row
    assert solvers.ttt_value((1, 1, 0, 2, 2, 0, 0, 0, 0), 2) == -1
    assert solvers.ttt_winner((1, 1, 1, 0, 0, 0, 0, 0, 0)) == 1
    assert solvers.equation_holds(["3", "+", "4", "=", "7"])
    assert solvers.equation_holds(["1", "2", "-", "5", "=", "7"])  # adjacent digits form 12
    assert solvers.equation_holds(["6", "÷", "2", "=", "3"])
    assert not solvers.equation_holds(["2", "x", "3", "=", "5"])
    assert not solvers.equation_holds(["3", "+", "=", "3"])


def test_two_hands_beat_one():
    bars = np.array([[0.0], [1.0], [2.0], [3.0]])
    tune = [0, 3, 0, 3]
    assert _close(solvers.two_hand_best(bars, tune), 0.0)  # one hand parks on each bar
    one_handed, _ = solvers.two_hand_cost(bars, tune, [0, 0, 0, 0])
    assert _close(one_handed, 9.0)


# --------------------------------------------------------------------------------------
# properties of every spec


def test_every_spec_compiles_from_existing_assets():
    summary = coverage(list(_specs()))
    assert summary["upgrades"] == EXPECTED_UPGRADES
    assert summary["composites"] >= MIN_COMPOSITES
    assert summary["base_tasks_without_upgrade"] == []
    assert summary["base_tasks_upgraded_twice"] == []
    assert summary["new_assets"] == 0
    assert len(BASE_TASKS) == EXPECTED_UPGRADES
    for compiled in _specs():
        spec = compiled.spec
        assert all(any(node.axis == axis for node in compiled.metrics) for axis in AXES), (
            f"{spec.id}: an axis has no metric"
        )
        assert (spec.kind == "upgrade") == (len(spec.base) == 1), f"{spec.id}: an upgrade has one base task"
        path = next(SPEC_ROOT.rglob(f"{spec.id}.yml"))
        assert path.parent.name == spec.kind, f"{spec.id}: filed under the wrong folder"


def test_idle_episode_earns_nothing_and_rewards_telescope():
    for compiled in _specs():
        result = dry_run(compiled)  # raises when the dense reward does not sum to the final score
        assert result.problems() == [], f"{compiled.id}: {result.problems()}"
        assert result.idle.total <= IDLE_TOLERANCE and not result.idle.success
        assert result.idle.success_weighted == 0.0


def test_catalog_lists_every_spec():
    text = render_catalog(list(_specs()))
    for compiled in _specs():
        assert f"`{compiled.id}`" in text or f"({compiled.id}" in text or compiled.id in text
    assert "Signal operators" in render_vocabulary()


# --------------------------------------------------------------------------------------
# the worked example


def test_demo_separates_what_a_goal_check_cannot():
    results = demo.run()
    expert, wrong_plane, shortcut, idle = (results[name] for name in ("expert", "wrong_plane", "shortcut", "idle"))
    # The final arrangement is the same in the first three episodes ...
    assert expert[1] and wrong_plane[1] and shortcut[1] and not idle[1]
    # ... the process score is not.
    assert expert[0].total > wrong_plane[0].total + 20 > shortcut[0].total + 20 > idle[0].total + 20
    assert expert[0].success and wrong_plane[0].success and not shortcut[0].success and not idle[0].success
    assert expert[0].total >= 99.0 and idle[0].total == 0.0
    assert wrong_plane[0].axes["plan"] < 0.05 and wrong_plane[0].axes["outcome"] > 0.99
    assert shortcut[0].axes["outcome"] < 0.05  # the rule drains the outcome credit


def test_dense_reward_sums_to_the_score_and_shaping_cancels():
    compiled = compile_spec(demo.SPEC_PATH)
    evaluation = compiled.run(demo.expert())
    reward = dense_reward(evaluation)
    assert _close(float(reward.score_increment.sum()), float(evaluation.score[-1] - evaluation.score[0]))
    # Potential-based shaping with a zero terminal potential adds a constant, -phi(s0), to every return.
    assert _close(float(reward.shaping.sum()), -float(reward.potential[0]), 1e-9)
    assert np.all(np.isfinite(reward.reward)) and reward.reward[0] == 0.0
    assert np.count_nonzero(np.abs(reward.score_increment) > 1e-12) > 10  # a dense signal, not one terminal bit


# --------------------------------------------------------------------------------------
# critical steps, the lesser miss, a scene that was reset


def _variant(spec_id: str, **changes) -> CompiledSpec:
    """A spec of the library with some of its top-level entries replaced; ``None`` drops one."""
    raw = {**copy.deepcopy(_spec(spec_id).spec.raw), **changes}
    return compile_spec({key: value for key, value in raw.items() if value is not None})


def test_critical_steps_decide_and_no_failed_run_reaches_a_passed_one():
    failed, passed = [], []
    for spec_id in dict.fromkeys(compiled.id for compiled, _ in _scripted_cases(per_spec=1)):
        compiled = _variant(spec_id, critical=["outcome", "plan"], success=None)
        for case in strategies.load_cases(spec_id):
            evaluation = compiled.run(case.build(compiled))
            card = evaluation.scorecard
            assert card.success == (min(card.axes["outcome"], card.axes["plan"]) >= 1.0 - 1e-9), (spec_id, case.name)
            assert _close(sum(card.points(axis) for axis in AXES), card.total, 1e-6), (spec_id, case.name)
            assert _close(float(dense_reward(evaluation).score_increment.sum()), card.total / 100 - evaluation.score[0])
            (passed if card.success else failed).append(card.total)
    assert len(passed) >= 50 and len(failed) >= 50, (len(passed), len(failed))
    assert max(failed) < 60.0 <= min(passed) + 1e-6, (max(failed), min(passed))


def test_critical_axes_and_a_success_condition_exclude_each_other():
    for changes in ({"critical": ["outcome", "plan"]}, {"critical": list(AXES), "success": None}, {"success": None}):
        try:
            _variant("align_blocks_tri_plane", **changes)
        except SpecError:
            continue
        raise AssertionError(f"{changes} compiled")


def test_a_few_more_actions_can_be_free():
    raw = _spec("align_blocks_tri_plane").spec.raw
    actions = {"sum": [{"ge": ["elapsed", float(second)]} for second in range(1, 6)]}  # one more every second, up to 5

    def spent(**options) -> np.ndarray:
        economy = [{"id": "actions", "use": "count_ratio", "count": actions, "best": 2, "gate": "none", **options}]
        evaluation = (
            compiled := _variant("align_blocks_tri_plane", metrics={**raw["metrics"], "economy": economy})
        ).run(idle_trace(compiled, steps=150))
        return evaluation.metric_series["economy.actions"][[int((n + 0.5) / evaluation.dt) for n in range(1, 6)]]

    for free, marks in ((0, [1, 1, 2 / 3, 2 / 4, 2 / 5]), (1, [1, 1, 1, 3 / 4, 3 / 5]), (2, [1, 1, 1, 1, 4 / 5])):
        assert np.allclose(spent(free=free), marks), (free, spent(free=free))
    for wrong in (-1, 1.5, True):
        try:
            spent(free=wrong)
        except SpecError:
            continue
        raise AssertionError(f"free: {wrong} compiled")


def test_travel_that_does_not_count():
    """What an entity travels is left out while its signal holds, also what it had travelled before."""
    raw = _spec("align_blocks_tri_plane").spec.raw
    late = {"ge": ["elapsed", 3.0]}

    def spent(**options) -> list[float]:
        way = {"id": "way", "use": "path_ratio", "of": ["cube0", "cube1"], "best": 0.1, "gate": "none", **options}
        compiled = _variant("align_blocks_tri_plane", metrics={**raw["metrics"], "economy": [way]})
        trace = idle_trace(compiled, steps=101)
        for name, metres in (("cube0", 0.1), ("cube1", 0.3)):
            trace.pos[name][:, 0] += np.linspace(0.0, metres, 101)
        evaluation = compiled.run(trace)
        return [round(float(evaluation.metric_series["economy.way"][step]), 6) for step in (25, 50, 100)]

    assert spent() == [1.0, 0.5, 0.25]
    assert spent(**{"except": {"cube1": late}}) == [1.0, 0.5, 1.0]
    for wrong in ({"cube2": late}, ["cube1"]):
        try:
            spent(**{"except": wrong})
        except SpecError:
            continue
        raise AssertionError(f"except: {wrong} compiled")


def test_the_lesser_miss_is_the_better_choice():
    """No option reaches the goal; the marks follow how much more the chosen one misses it than the best. Of two that hold at
    the same time the better one counts, whichever is listed first."""
    raw = _spec("align_blocks_tri_plane").spec.raw
    chosen = {
        "far_off": {"or": [{"lt": ["elapsed", 2.0]}, {"ge": ["elapsed", 4.0]}]},
        "best": {"and": [{"ge": ["elapsed", 1.0]}, {"lt": ["elapsed", 2.0]}]},
        "as_good": {"and": [{"ge": ["elapsed", 2.0]}, {"lt": ["elapsed", 3.0]}]},
        "worse": {"and": [{"ge": ["elapsed", 3.0]}, {"lt": ["elapsed", 4.0]}]},
    }
    miss = {"best": 1.5, "as_good": 1.9, "worse": 3.5, "far_off": 9.0}
    decision = {"oracle": "least_miss", "options": miss, "chosen": chosen, "zero_at": 4.0, "tie": 0.5}
    compiled = _variant("align_blocks_tri_plane", decisions={**raw["decisions"], "plane": decision}, metrics={
        **raw["metrics"], "economy": [{"id": "travel", "use": "excess", "signal": "ruler_touch", "allow": 1}]
    })  # fmt: skip
    evaluation = compiled.run(idle_trace(compiled, steps=120))
    plan = evaluation.axis_series["plan"]
    for seconds, value in ((0.5, 0.0), (1.5, 1.0), (2.5, 1.0), (3.5, 0.5), (5.0, 0.0)):
        assert _close(plan[int(seconds / evaluation.dt)], value), (seconds, plan[int(seconds / evaluation.dt)])
    card = evaluation.scorecard.decisions[0]
    assert card["choice"] == "far_off" and card["optimal_choice"] == "best" and card["optimal_cost"] == 1.5


def test_a_sequence_that_counts_from_its_first_symbol():
    """What comes after a wrong symbol is worth nothing, and one symbol too many makes it another sequence."""
    raw = _spec("align_blocks_tri_plane").spec.raw

    def judged(*target: str) -> list[float]:
        stream = {name: {"ge": ["elapsed", float(second)]} for second, name in enumerate("abc", 1)}
        decision = {"oracle": "sequence", "target": list(target), "measure": "prefix", "stream": stream}
        compiled = _variant("align_blocks_tri_plane", decisions={**raw["decisions"], "plane": decision})
        trace = idle_trace(compiled, steps=120)
        cards = [compiled.run(trace.head(int(t / trace.dt))).scorecard for t in (0.5, 1.5, 2.5, 3.5)]
        return [next(d["quality"] for d in card.decisions if d["id"] == "plane") for card in cards]

    for target, marks in (("ab", (0, 1 / 2, 1, 2 / 3)), ("acb", (0, 1 / 3, 1 / 3, 1 / 3)), ("ba", (0, 0, 0, 0))):
        assert np.allclose(judged(*target), marks, atol=1e-4), (target, judged(*target))


def test_what_a_load_is_worth_can_depend_on_its_order():
    """Full marks for the best load in its best order, none for one that is worth no more than the second best can be, and only
    what counts of a load that does not fit."""
    raw = _spec("pack_objects_into_box_knapsack").spec.raw
    loads = [[80, ["car"]], [243, ["shoe", "hammer"]], [200, ["shoe", "car"]]]

    def judged(packed: tuple[str, ...], worth: float, loads: list = loads) -> dict:
        load = {name: {"gt": ["elapsed", 0.5 if name in packed else 1e6]} for name in ("car", "hammer", "shoe")}
        made_up = {"loads": {"doc": "made up", "example": loads}}
        decision = {"oracle": "arranged_load", "load": load, "loads": "$loads", "worth": worth, "counts": worth / 2}
        compiled = _variant(
            "pack_objects_into_box_knapsack",
            params={**raw["params"], **made_up},
            decisions={"load": decision},
            success=None,
            critical=["outcome", "plan"],
            metrics={**raw["metrics"], "plan": [{"id": "best_set", "use": "regret", "decision": "load"}]},
        )
        return compiled.evaluate(idle_trace(compiled, steps=40)).decisions[0]

    best = judged(("shoe", "hammer"), 243)
    assert _close(best["regret"], 0.0) and best["optimal_choice"] == ["hammer", "shoe"] == best["choice"]
    assert _close(judged(("shoe", "hammer"), 225)["regret"], 18 / 43, 1e-4)  # the best things, another order
    assert _close(judged(("shoe", "car"), 200)["regret"], 1.0)
    assert _close(judged(("car",), 80)["regret"], 1.0)
    crammed = judged(("shoe", "car", "hammer"), 480)  # not in the list, so half of it does not lie as it should
    assert _close(crammed["regret"], 3 / 43, 1e-4) and crammed["detail"] == {"fits": False}
    try:
        judged(("car",), 80, loads[:1])
    except TraceError:
        return
    raise AssertionError("a choice between loads that are all worth the same was accepted")


def test_what_was_seen_before_a_reset_still_counts_after_it():
    raw = _spec("align_blocks_tri_plane").spec.raw
    signals = {
        **raw["signals"],
        "seen": {"latch": {"gt": ["elapsed", 2.0]}},
        "known": {"or": ["seen", {"remembered": "seen"}]},
    }
    staging = [{"id": "knew", "use": "level", "signal": "known", "at": "start"}]
    compiled = _variant(
        "align_blocks_tri_plane",
        signals=signals,
        remembers=["seen"],
        metrics={**raw["metrics"], "staging": staging},
        critical=["outcome", "plan"],
        success=None,
    )
    short, long = idle_trace(compiled, steps=20), idle_trace(compiled, steps=80)
    assert compiled.evaluate(long).axes["staging"] == 0.0
    assert compiled.evaluate([short, long]).axes["staging"] == 0.0
    card = compiled.evaluate([long, short])
    assert card.axes["staging"] == 1.0 and len(card.earlier) == 1 and card.earlier[0].axes["staging"] == 0.0
    assert "earlier_attempts" in card.to_dict() and "attempt 1" in card.format()
    try:
        _variant("align_blocks_tri_plane", signals={**raw["signals"], "known": {"remembered": "line_err"}})
    except SpecError:
        return
    raise AssertionError("a signal that is not listed under remembers was accepted")


def test_the_reward_of_a_step_does_not_depend_on_what_follows():
    """Cut an episode short and let the scene stand still instead: the score up to the cut is unchanged."""
    checked = 0
    for compiled, case in _scripted_cases(per_spec=2):
        trace = case.build(compiled)
        running = compiled.run(trace).score
        for cut in sorted({int(v) for v in np.linspace(3, trace.steps - 2, 4)}):
            other = compiled.run(trace.head(cut + 1).held_still(15)).score
            gap = float(np.abs(other[: cut + 1] - running[: cut + 1]).max())
            assert gap <= 1e-9, (
                f"{compiled.id}/{case.name}: score before step {cut} changes by {100 * gap:.2f} with the future"
            )
            checked += 1
    assert checked >= 100
    for compiled in _specs():  # random episodes: events in unusual orders, every input exercised
        for seed in (0, 1):
            trace = random_trace(compiled, steps=120, seed=seed)
            running = compiled.run(trace).score
            for cut in (30, 60, 90):
                other = compiled.run(trace.head(cut + 1).held_still(10)).score
                gap = float(np.abs(other[: cut + 1] - running[: cut + 1]).max())
                assert gap <= 1e-9, (
                    f"{compiled.id}, random episode {seed}: score before step {cut} changes with the future"
                )


def test_the_step_limit_is_never_scored():
    """It says when an episode is broken off, and nothing else: with another limit the same run gets the same score."""
    for compiled, case in _scripted_cases(per_spec=2):
        trace, other = case.build(compiled), _variant(compiled.id, step_lim=7 * compiled.spec.step_lim)
        assert np.array_equal(other.run(trace).score, compiled.run(trace).score), (compiled.id, case.name)


def test_events_that_need_hindsight_do_not_compile():
    """'The last time X' is known only when the episode is over, so no reward could be paid for it in time."""

    def with_event(event):
        spec = load_yaml(demo.SPEC_PATH)
        spec["events"] = {**spec.get("events", {}), "e_probe": event}
        spec["signals"]["probe"] = {"fired": "e_probe"}
        return spec

    for event in ({"last": "coplanar"}, {"fall": ["coplanar", -1]}, {"rise": ["coplanar", 0]}, {"mark": ["note", -1]}):
        try:
            compile_spec(with_event(event))
        except SpecError as error:
            assert "only known once the episode is over" in str(error), str(error)
        else:
            raise AssertionError(f"{event} compiled")
    compile_spec(with_event({"fall": ["coplanar", 2]}))


def _nudged(trace: Trace, sign: float) -> Trace:
    """The same episode with every body moved by about a nanometre, each in a direction of its own."""
    rng = np.random.default_rng(7)
    out = trace.head(trace.steps)
    for name in sorted(out.pos):
        out.pos[name] = out.pos[name] + sign * 1e-9 * rng.uniform(0.5, 1.0, size=3)
    return out


def test_scripted_episodes_do_not_sit_on_a_threshold():
    """A score that moves when every body moves by a nanometre would differ from one machine to the next."""
    fragile = []
    for compiled, case in _scripted_cases():
        trace = case.build(compiled)
        base = compiled.evaluate(trace)
        for sign in (1.0, -1.0):
            card = compiled.evaluate(_nudged(trace, sign))
            if abs(card.total - base.total) > 0.05 or card.success != base.success:
                fragile.append(f"{compiled.id}/{case.name} ({base.total:.2f} or {card.total:.2f})")
                break
    assert not fragile, "on a threshold: " + "; ".join(fragile)


def test_trace_round_trip_keeps_the_score():
    compiled = compile_spec(demo.SPEC_PATH)
    trace = demo.wrong_plane()
    before = compiled.evaluate(trace)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "episode.npz"
        trace.save(path)
        after = compiled.evaluate(Trace.load(path))
    assert _close(before.total, after.total, 1e-9) and before.success == after.success
    assert before.to_dict()["metrics"] == after.to_dict()["metrics"]


def test_what_the_sensors_show_of_the_scene_before_is_no_grasp():
    """At the first step alone something can seem to be held, left over from the scene before the reset. A grasp goes on."""
    builder, pose = TraceBuilder(0.05), ((0.0, 0.0, 0.0), None)
    for step in range(4):
        builder.add_frame({"a": pose, "b": pose}, held={"a": "left" if step == 0 else None, "b": "right"})
    trace = builder.build()
    assert not trace.held["a"].any() and (trace.held["b"] == ARM_CODES["right"]).all()
    trace.held["a"] = np.array(
        [ARM_CODES["left"], 0, 0, 0], dtype=np.int8
    )  # as recordings have it that were made before
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "episode.npz"
        trace.save(path)
        assert not Trace.load(path).held["a"].any()


# --------------------------------------------------------------------------------------
# scripted strategies


def test_scripted_strategies_meet_their_expectations():
    results, _missing = _strategy_results()
    found = strategies.problems(results)
    assert not found, "\n".join(found)
    assert len(results) >= MIN_COMPOSITES


def test_every_spec_has_a_reference_execution():
    results, missing = _strategy_results()
    assert missing == [], f"specs without a strategy file: {missing}"
    for spec_id, spec_results in results.items():
        reference = spec_results[0].card
        assert reference is not None and reference.success, f"{spec_id}: the reference execution does not succeed"
        assert reference.total >= strategies.REFERENCE_FLOOR, (
            f"{spec_id}: reference execution scores {reference.total:.1f}"
        )
        assert len(spec_results) >= 3, f"{spec_id}: needs a reference execution and at least two flawed cases"


# Decisions whose admissible answers all cost the same on the nominal scene: only admissibility is decided.
ADMISSIBILITY_ONLY = {("plug_in_charger_two_outlets", "outlets")}


def test_every_decision_has_something_at_stake_on_its_nominal_scene():
    """A reference choice as good as the optimum leaves nothing to decide; the decisions of that kind are listed."""
    results, _ = _strategy_results()
    flat = set()
    for spec_id, spec_results in results.items():
        for decision in spec_results[0].card.decisions:
            best, reference = decision["optimal_cost"], decision["reference_cost"]
            if reference - best <= max(1e-9, 0.02 * abs(best)):  # the indifference band of solvers.norm_regret
                flat.add((spec_id, decision["id"]))
    assert flat == ADMISSIBILITY_ONLY, f"decisions with nothing at stake on the nominal scene: {sorted(flat)}"


def test_same_terminal_state_different_score():
    """The claim of the whole framework, on four tasks: equal outcomes, unequal process scores."""
    results, _ = _strategy_results()
    pairs = [
        ("breakfast_service", "work_while_it_toasts", "pour_first", "plan"),
        ("key_under_cups", "right_cup_first", "all_three_cups", "plan"),
        ("sweep_minority_sort", "pick_the_few", "pick_the_many", "plan"),
        ("ruler_rake_and_sort", "one_stroke", "three_strokes", "economy"),
    ]
    for spec_id, good, worse, axis in pairs:
        cards = {result.case.name: result.card for result in results[spec_id]}
        assert cards[good].success and cards[worse].success
        assert _close(cards[good].axes["outcome"], 1.0, 1e-6) and _close(cards[worse].axes["outcome"], 1.0, 1e-6)
        assert cards[worse].axes[axis] < cards[good].axes[axis] - 0.1
        assert cards[worse].total < cards[good].total - 4.0


def test_a_broken_rule_fails_an_otherwise_perfect_final_state():
    results, _ = _strategy_results()
    cards = {result.case.name: result.card for result in results["power_up_workstation"]}
    live = cards["plug_in_live"]
    assert not live.success and [rule.id for rule in live.rules if rule.broken] == ["never_plug_into_a_live_strip"]
    assert live.success_weighted == 0.0 and cards["switch_off_first"].success_weighted >= 99.0
    # The declared precedence is part of the schedule: plugging in first is not a valid order at all.
    setup = next(decision for decision in live.decisions if decision["id"] == "setup")
    assert setup["quality"] == 0.0


def test_oracles_declare_the_holds_they_read():
    """An oracle that asks whether an object is in a hand needs its grasp record, whatever the signals read."""
    spec = load_yaml(SPEC_ROOT / "upgrade" / "sweep_blocks_two_zone.yml")
    assert spec["signals"]["bracing"] == {"or": [{"contact": ["grippers", "pan"]}, {"held": "pan"}]}
    spec["signals"]["bracing"] = {"contact": ["grippers", "pan"]}  # now only the site decision asks about the pan
    assert "pan" in compile_spec(spec).requirements.held
    for spec_id in ("stack_blocks_equal_towers", "solve_equation_many_solutions", "play_tic_tac_toe_to_win"):
        compiled = _spec(spec_id)
        targets = [name for name in compiled.spec.objects if compiled.spec.role_of(name) == "target"]
        assert targets and set(targets) <= compiled.requirements.held, spec_id


def test_a_flickering_contact_is_counted_once_when_a_gap_is_asked_for():
    """Contact in physics chatters; ``rises`` with ``gap`` counts a switch-on only after that long off."""
    compiled = _spec("sweep_blocks_two_zone")
    trace = idle_trace(compiled, steps=60)
    held = np.zeros(trace.steps, dtype=np.int8)
    held[[5, 7, 9, 30, 31, 33]] = ARM_CODES["left"]
    trace.held["pan"] = held
    plain, spaced, far = compiled.series(
        trace,
        {"rises": {"held": "pan"}},
        {"rises": {"value": {"held": "pan"}, "gap": 0.1}},
        {"rises": {"value": {"held": "pan"}, "gap": 2.0}},
    ).values()
    assert (plain[-1], spaced[-1], far[-1]) == (5.0, 2.0, 1.0)


def test_falling_pushing_and_sticking_out():
    """What a hand lowers has not fallen; only motion in contact counts as pushed, with a hand beside it only if asked for;
    corners count when turned."""
    compiled = _spec("align_blocks_tri_plane")
    trace = idle_trace(compiled, steps=40)
    region = compiled.spec.regions["stand_top"]
    centre = trace.pos["stand"][0] + np.array([0.0, 0.0, region.top])
    path = np.repeat(centre[None], 40, axis=0)
    path[:, 0] += region.half[0] - 0.02  # a 4 cm block, flush with the short edge
    path[5:, 2] -= 0.03  # lowered by a hand
    path[20:, 2] -= 0.05  # dropped
    path[30:, 0] += np.linspace(0.001, 0.010, 10)  # pushed for the first half of the way only
    trace.pos["cube0"] = path
    held = np.zeros(40, dtype=np.int8)
    held[:10] = ARM_CODES["left"]
    trace.held["cube0"] = held
    touching = np.zeros(40, dtype=bool)
    touching[30:35] = True
    trace.contacts[("cube0", "ruler")] = touching
    trace.contacts[("cube0", "left_gripper")] = touching & (np.arange(40) < 32)
    fallen, pushed, by_hand_too, flush, turned = compiled.series(
        trace,
        {"fallen": "cube0"},
        {"pushed": ["cube0", "ruler"]},
        {"pushed": {"of": "cube0", "by": "ruler", "hand_too": True}},
        {"overhang": ["cube0", "stand_top", 0.04]},
        {"overhang": ["cube0", "stand_top", 0.05]},
    ).values()
    assert abs(fallen[-1] - 0.05) < 1e-9 and fallen[10] == 0.0
    rocking = path.copy()
    rocking[30:, 2] += np.tile([0.008, 0.0], 5)  # goes up and down by 8 mm five times, which is no fall of 4 cm more
    rocking[36:, 2] -= 0.02  # and a second fall that is shorter than the first
    trace.pos["cube0"] = rocking
    (again,) = compiled.series(trace, {"fallen": "cube0"}).values()
    assert abs(again[-1] - 0.05) < 1e-9 and np.all(np.diff(again) >= 0.0)
    held[24:28] = ARM_CODES["left"]
    (since,) = compiled.series(trace, {"fallen": {"of": "cube0", "since_held": True}}).values()
    assert since[26] == 0.0 and abs(since[-1] - 0.028) < 1e-9
    trace.pos["cube0"] = path
    assert abs(pushed[-1] - 0.003) < 1e-9 and abs(by_hand_too[-1] - 0.005) < 1e-9
    assert flush[0] < 1e-9 and abs(turned[0] - 0.005) < 1e-9
    quarter = np.array([np.cos(np.pi / 8), 0.0, 0.0, np.sin(np.pi / 8)])
    trace.quat["cube0"] = np.broadcast_to(quarter, trace.quat["cube0"].shape).copy()
    (corner,) = compiled.series(trace, {"overhang": ["cube0", "stand_top", 0.04]}).values()
    assert abs(corner[0] - 0.02 * (2**0.5 - 1)) < 1e-9


def test_a_cube_is_read_on_whichever_side_it_lies():
    """Turned onto any side about its middle, a cube keeps its place, its height and its heading modulo 90 degrees."""
    rng = np.random.default_rng(3)
    yaw = geo.yaw_to_quat(rng.uniform(-np.pi, np.pi, 24))
    pos = rng.uniform(-0.3, 0.3, (24, 3))
    half = (0.0, 0.0, 0.02)
    quarters = [
        geo.quat_multiply(a, b) for a in _quarter_turns("x") for b in (*_quarter_turns("y"), *_quarter_turns("z"))
    ]
    for turn in quarters:
        lies = np.array([geo.quat_multiply(q, turn) for q in yaw])
        moved = pos + geo.quat_rotate(yaw, half) - geo.quat_rotate(lies, half)
        there, facing = geo.stand_cube(moved, lies, 0.04)
        assert np.allclose(there, pos)
        assert np.all(geo.axis_tilt(facing) < 1e-6)
        assert np.all(np.abs(geo.wrap_angle(geo.quat_yaw(facing) - geo.quat_yaw(yaw), np.pi / 2)) < 1e-6)


def test_the_edge_of_a_cube_can_differ_from_scene_to_scene():
    """``cube: $name`` takes the length from the episode's parameters, which decide where the middle of the block is."""
    raw = _spec("align_blocks_tri_plane").spec.raw
    label = next(key for key, entry in raw["assets"].items() if entry.get("count"))
    params = {**(raw.get("params") or {}), "its_edge": {"doc": "how long the block is", "example": 0.05}}

    def with_edge(edge) -> CompiledSpec:
        assets = {**raw["assets"], label: {**raw["assets"][label], "cube": edge}}
        return _variant("align_blocks_tri_plane", assets=assets, params=params)

    compiled = with_edge("$its_edge")
    name = compiled.spec.assets[label].members[0]
    trace = idle_trace(compiled, steps=3)
    trace.quat[name][:] = np.sqrt([0.5, 0.5, 0.0, 0.0])  # it lies on its side
    for edge in (0.05, 0.02):
        trace.params["its_edge"] = edge
        found = compiled.series(trace, {"z": name})
        assert np.allclose(*found.values(), geo.stand_cube(trace.pos[name], trace.quat[name], edge)[0][:, 2]), edge
    for wrong in ("$nobody_declared_this", "its_edge", -0.04, True):
        try:
            with_edge(wrong)
        except SpecError:
            continue
        raise AssertionError(f"cube: {wrong} compiled")


def test_a_row_is_straight_when_flush_or_centred():
    """The row error is the widest gap under a ruler, and cubes of two sizes may be flush on either side or centred."""
    edges = np.array([0.03, 0.04, 0.04, 0.03])
    along = np.array([-0.055, -0.02, 0.02, 0.055])
    turn = np.radians([0.0, 90.0, 180.0, 270.0])
    for heading in np.radians([0.0, 17.0, 100.0, -65.0]):
        direction, normal = (np.array([np.cos(a), np.sin(a)]) for a in (heading, heading + np.pi / 2))

        def error(across, twist=(0.0, 0.0, 0.0, 0.0)) -> float:
            points = along[:, None] * direction + np.asarray(across)[:, None] * normal  # noqa: B023
            return float(geo.row_error(points[None], (heading + turn + twist)[None], edges)[0])  # noqa: B023

        for straight in (np.zeros(4), edges / 2, -edges / 2):
            assert error(straight) < 2e-4, (heading, straight)
        for off in (0.001, 0.003, 0.010):  # one big block in the middle sticks out: the ruler lies on it and the ends
            assert abs(error((0.0, off, 0.0, 0.0)) - off) < 4e-4, (heading, off, error((0.0, off, 0.0, 0.0)))
        # A big block that is turned by 10 degrees has one end of its face 6.9 mm further out than the other. Turning
        # the ruler a little towards it takes 1.1 mm off that.
        assert abs(error(np.zeros(4), (0.0, np.radians(10.0), 0.0, 0.0)) - 0.0058) < 3e-4


def test_which_side_of_a_line():
    compiled = _spec("align_blocks_tri_plane")
    trace = idle_trace(compiled, steps=3)
    trace.pos["cube0"][:], trace.pos["cube1"][:] = (0.1, 0.1, 0.0), (0.3, 0.3, 0.0)
    trace.pos["cube2"][:] = [(0.1, 0.2, 0.5), (0.2, 0.1, 0.0), (0.9, 0.9, 0.0)]
    query = {"beyond": ["cube2", ["cube0", "cube1"]]}
    distance, side = compiled.series(trace, query, {"sign": query}).values()
    assert np.allclose(distance, [0.1 / 2**0.5, -0.1 / 2**0.5, 0.0]) and list(side[:2]) == [1.0, -1.0]


def test_an_arm_is_retracted_when_it_is_back_or_further_back_or_out():
    compiled = _spec("align_blocks_tri_plane")
    inwards = np.array([
        [0.0, 0.0, 0.0], [0.08, 0.10, -0.02], [0.0, -0.24, 0.0], [0.0, 0.0, 0.30], [-0.24, -0.24, 0.10], [-0.24, 0.0, 0.0],
        [0.23, -0.06, 0.0], [0.30, -0.11, 0.20], [0.0, 0.0, -0.045], [-0.05, -0.24, -0.16],
        [0.0, 0.16, 0.0], [0.16, 0.0, 0.0], [0.0, 0.0, -0.055], [0.24, -0.05, 0.30], [-0.24, 0.16, 0.0], [-0.24, 0.0, -0.16],
        [0.30, -0.09, 0.0], [0.05, -0.02, -0.14],
    ])  # fmt: skip
    for hand, side in (("left_ee", 1.0), ("right_ee", -1.0)):
        trace = idle_trace(compiled, steps=len(inwards))
        assert np.sign(trace.pos[hand][0][0]) == -side
        trace.pos[hand] = trace.pos[hand] + inwards * (side, 1.0, 1.0)
        (home,) = compiled.series(trace, "arms_home").values()
        assert list(home) == [1] * 10 + [0] * 8, (hand, home)


def test_distance_to_the_edge_of_an_ellipse():
    """Against the nearest of many points on the edge; for a circle also against the exact distance."""
    rng = np.random.default_rng(5)
    angle = np.linspace(0.0, 2 * np.pi, 20000, endpoint=False)
    for half in ((0.13, 0.0925), (0.093, 0.05), (0.02, 0.10), (0.05, 0.05)):
        points = rng.uniform(-1.3, 1.3, (200, 2)) * np.array(half)
        edge = np.stack([half[0] * np.cos(angle), half[1] * np.sin(angle)], axis=1)
        nearest = np.array([np.linalg.norm(edge - point, axis=1).min() for point in points])
        inside = ((points / half) ** 2).sum(axis=1) < 1.0
        found = geo.ellipse_distance(points, half)
        assert np.all((found < 0) == inside)
        assert np.abs(np.abs(found) - nearest).max() < 1e-5, (half, np.abs(np.abs(found) - nearest).max())
    assert np.allclose(geo.ellipse_distance(np.array([[0.07, 0.0], [0.0, 0.01]]), (0.05, 0.05)), [0.02, -0.04])


def test_a_surface_can_be_an_ellipse():
    """What stands beyond the curved edge is not on it, although a box of that size would hold it."""
    raw = copy.deepcopy(_spec("align_blocks_tri_plane").spec.raw)
    raw["regions"]["stand_top"]["shape"] = "ellipse"
    round_one, square_one = compile_spec(raw), _spec("align_blocks_tri_plane")
    region = square_one.spec.regions["stand_top"]
    trace = idle_trace(square_one, steps=2)
    top = trace.pos["stand"][0] + np.array([0.0, 0.0, region.top])
    for share, on_the_ellipse in ((0.65, True), (0.75, False)):  # of both half axes: 1/sqrt(2) lies on the edge
        trace.pos["cube0"][:] = top + np.array([share * region.half[0], share * region.half[1], 0.0])
        query = {"on": ["cube0", "stand_top"]}
        assert square_one.series(trace, query)[repr(query)].all()
        assert round_one.series(trace, query)[repr(query)].all() == on_the_ellipse, share


def test_area_that_two_shapes_share():
    square = np.array([[-0.5, -0.5], [0.5, -0.5], [0.5, 0.5], [-0.5, 0.5]])

    def turned(points, angle, shift=(0.0, 0.0)):
        cos, sin = np.cos(angle), np.sin(angle)
        return (points @ np.array([[cos, sin], [-sin, cos]]) + shift)[None]

    for first, second, area in (
        (turned(square, 0.0), turned(square, 0.0), 1.0),
        (turned(square, 0.3, (5.0, 2.0)), turned(square, 0.3, (5.0, 2.0)), 1.0),
        (turned(square, 0.0), turned(square, np.pi / 4), 2.0 * (2.0**0.5 - 1.0)),  # an octagon
        (turned(square, 0.0), turned(square, 0.0, (0.25, 0.5)), 0.375),
        (turned(square, 0.0), turned(0.5 * square, 1.0), 0.25),  # one within the other
        (turned(square, 0.0), turned(square, 0.7, (2.0, 0.0)), 0.0),
    ):
        assert _close(float(geo.convex_overlap(first, second)[0]), area, 1e-9), area
        assert _close(float(geo.convex_overlap(second, first)[0]), area, 1e-9), area
    rng = np.random.default_rng(11)  # and pairs of rectangles in any position, against counting points
    grid = np.stack(np.meshgrid(*[np.arange(-1.5, 1.5, 0.01) + 0.005] * 2), axis=-1).reshape(-1, 2)
    for _ in range(20):
        sizes, angles, shifts = rng.uniform(0.2, 1.2, (2, 2)), rng.uniform(-3, 3, 2), rng.uniform(-0.5, 0.5, (2, 2))
        shapes = [turned(square * size, a, s) for size, a, s in zip(sizes, angles, shifts, strict=True)]
        within = np.ones(len(grid), dtype=bool)
        for size, a, s in zip(sizes, angles, shifts, strict=True):
            local = (grid - s) @ np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
            within &= np.all(np.abs(local) <= size / 2, axis=1)
        assert abs(float(geo.convex_overlap(*shapes)[0]) - 1e-4 * within.sum()) < 0.01


def test_unmatched_area_deals_out_the_blocks():
    """What stays bare plus what sticks out; a block counts for one outline only, and one that misses costs nothing."""
    t = [[-0.04, -0.02, -0.03, 0.03], [-0.02, 0.04, -0.01, 0.01]]  # 24 cm2
    wide = [[-0.05, -0.02, -0.04, 0.04], [-0.02, 0.05, -0.01, 0.01]]  # 38 cm2, contains the T
    raw = copy.deepcopy(_spec("push_T_two_targets").spec.raw)
    raw["params"] = {**raw.get("params", {}), "shapes": {"doc": "bars and stems", "example": {
        "t": t, "brick": t, "outline0": t, "outline1": wide
    }}}  # fmt: skip
    compiled = compile_spec(raw)
    trace = idle_trace(compiled, steps=5)
    places = {"outline0": (0.2, 0.0), "outline1": (-0.2, 0.0), "t": (0.0, 0.3), "brick": (0.0, -0.3)}
    for name, place in places.items():
        trace.pos[name][:, :2] = place
    trace.pos["t"][1:, :2] = places["outline1"]  # step 1: only the T, on the wide outline
    trace.pos["brick"][2:, :2] = places["outline0"]  # step 2: and the other one on the one that it matches
    trace.pos["brick"][3, 0] += 0.01  # step 3: 1 cm off, along its stem
    trace.pos["brick"][4:, :2] = places["outline1"]  # step 4: both on the wide outline, one on the other: one counts
    areas = {"unmatched": [["t", "brick"], ["outline0", "outline1"], "$shapes"]}
    cover = {"covers": ["brick", "outline0", "$shapes"]}
    unmatched, covers = (1e4 * v for v in compiled.series(trace, areas, cover).values())
    assert np.allclose(unmatched[[0, 1, 2, 4]], [24 + 38, 24 + 14, 14, 24 + 14]), unmatched
    bare = 1.0 * 6.0  # moved by 1 cm along the stem, the T leaves this strip of its outline bare and as much sticks out
    assert _close(unmatched[3], 14 + 2 * bare, 1e-6), unmatched
    assert np.allclose(covers / 1e4, [0.0, 0.0, 1.0, 1.0 - bare / 24, 0.0]), covers


def test_two_blocks_can_share_an_outline():
    """Side by side both cover it; what lies on the other one covers nothing, and what sticks out more than it covers is
    left out."""
    raw = copy.deepcopy(_spec("push_T_two_targets").spec.raw)
    raw["params"] = {**raw.get("params", {}), "shapes": {"doc": "plain rectangles", "example": {
        "t": [[-0.03, 0.03, -0.02, 0.02]], "brick": [[-0.02, 0.02, -0.02, 0.02]],  # 24 and 16 cm2
        "outline0": [[-0.05, 0.05, -0.02, 0.02]], "outline1": [[-0.01, 0.01, -0.01, 0.01]],  # 40 and 4 cm2
    }}}  # fmt: skip
    compiled = compile_spec(raw)
    trace = idle_trace(compiled, steps=5)
    trace.pos["outline0"][:, :2], trace.pos["outline1"][:, :2] = (0.0, 0.0), (0.0, 0.3)
    trace.pos["t"][:, :2] = (-0.02, 0.0)
    trace.pos["brick"][:, :2] = [(0.2, 0.0), (0.03, 0.0), (0.05, 0.0), (0.01, 0.0), (0.0, 0.3)]
    query = {"unmatched": [["t", "brick"], ["outline0", "outline1"], "$shapes"]}
    unmatched = 1e4 * compiled.series(trace, query)[repr(query)]
    # Far off; right beside; 2 cm further, half outside; half of it on the other one; on an outline a quarter of its size.
    assert np.allclose(unmatched, [20, 4, 20, 20, 20]), unmatched


def test_best_place_of_one_shape_on_another():
    """A block that is shorter than its outline lies best where bar covers bar, not where the middles meet."""
    t = [[-0.04, -0.02, -0.03, 0.03], [-0.02, 0.04, -0.01, 0.01]]
    wide = [[-0.05, -0.02, -0.04, 0.04], [-0.02, 0.05, -0.01, 0.01]]  # its bar has 1 cm to spare for that of the T
    long = [[-0.05, -0.03, -0.03, 0.03], [-0.03, 0.07, -0.01, 0.01]]
    assert np.allclose(geo.best_shift(t, wide), (-0.005, 0.0024))
    assert np.allclose(geo.best_shift(t, long), (-0.01, 0.0024))
    raw = copy.deepcopy(_spec("push_T_two_targets").spec.raw)
    raw["params"] = {**raw.get("params", {}), "shapes": {"doc": "bars and stems", "example": {
        "t": t, "brick": t, "outline0": long, "outline1": wide
    }}}  # fmt: skip
    compiled = compile_spec(raw)
    trace = idle_trace(compiled, steps=3)
    trace.pos["outline0"][:, :2] = (0.2, 0.1)
    trace.quat["outline0"][:] = trace.quat["t"][:] = (np.cos(np.pi / 4), 0.0, 0.0, np.sin(np.pi / 4))  # a quarter turn
    trace.pos["t"][:, :2] = [(0.2, 0.09), (0.2, 0.1), (0.203, 0.09)]
    query = {"off_best_place": ["t", "outline0", "$shapes"]}
    assert np.allclose(compiled.series(trace, query)[repr(query)], [0.0, 0.01, 0.003], atol=1e-6)


def _tees(outlines: dict, steps: int) -> tuple[CompiledSpec, Trace]:
    """A T of 24 cm2 and some red shapes 40 cm apart from each other, all pointing along x."""
    raw = copy.deepcopy(_spec("push_T_two_targets").spec.raw)
    t = [[-0.04, -0.02, -0.03, 0.03], [-0.02, 0.04, -0.01, 0.01]]
    raw["params"] = {**raw.get("params", {}), "shapes": {"doc": "bars and stems", "example": {"t": t, **outlines}}}
    compiled = compile_spec(raw)
    trace = idle_trace(compiled, steps=steps)
    for n, name in enumerate(outlines):
        trace.pos[name][:] = (0.4 * n, 0.0, 0.0)
    for name in ("t", *outlines):
        trace.quat[name][:] = (1.0, 0.0, 0.0, 0.0)
    trace.pos["t"][:] = (0.0, 0.3, 0.0)
    return compiled, trace


def test_best_lay_on_a_lopsided_shape():
    """Bar on bar or stem on stem, whichever covers more, where the stem is not in the middle; checked by trying."""
    t = [[-0.04, -0.02, -0.03, 0.03], [-0.02, 0.04, -0.01, 0.01]]
    short = [
        [-0.01, 0.01, -0.03, 0.03],
        [0.01, 0.05, 0.005, 0.025],
    ]  # the bar of the T, and a shorter stem 1.5 cm aside
    area, place = geo.best_lay(t, short)
    assert np.allclose((area, *place), (0.0017, 0.03, 0.015, 0)), (
        area,
        place,
    )  # the stem is covered, and most of the bar
    away = [[-0.01, 0.01, -0.01, 0.05], [0.01, 0.07, -0.01, 0.01]]  # the stem of the T, and its bar 2 cm aside
    area, place = geo.best_lay(t, away)
    assert np.allclose((area, *place), (0.002, 0.03, 0.0, 0)), (
        area,
        place,
    )  # on the stem, a third of the bar in the open
    turned = [[-y1, -y0, x0, x1] for x0, x1, y0, y1 in away]
    area, place = geo.best_lay(t, turned)
    assert np.allclose((area, *place), (0.002, 0.0, 0.03, 1)), (area, place)
    rng = np.random.default_rng(3)
    for _ in range(12):
        bar, stem, thick, aside = (
            rng.uniform(0.04, 0.1),
            rng.uniform(0.03, 0.1),
            rng.uniform(0.01, 0.04),
            rng.uniform(0, 0.02),
        )
        red = [[0.0, thick, -bar / 2, bar / 2], [thick, thick + stem, aside - 0.01, aside + 0.01]]
        area, (x, y, quarter) = geo.best_lay(t, red)
        tried = np.stack([*rng.uniform(-0.08, 0.2, (2, 4000)), np.zeros(4000)], axis=1) - (0.0, 0.06, 0.0)
        tried[0] = (x, y, 0.0)
        yaw = np.pi / 2 * rng.integers(4, size=4000)
        yaw[0] = np.pi / 2 * quarter
        blocks, reds = geo.rect_corners(t, tried, yaw), geo.rect_corners(red, 0 * tried, 0 * yaw)
        laps = sum(geo.convex_overlap(blocks[:, i], reds[:, j]) for i in range(2) for j in range(2))
        assert _close(laps[0], area, 1e-9) and laps.max() <= area + 1e-9, (area, laps[0], laps.max())


def test_a_block_is_laid_once_it_has_come_to_rest():
    """The tries of push T: resting on a shape counts, passing over it in short pushes does not, and only another shape is
    another try."""
    outlines = {
        "outline0": [[-0.01, 0.01, -0.03, 0.03], [0.01, 0.03, 0.005, 0.025]],
        "outline1": [[-0.01, 0.01, -0.01, 0.05], [0.01, 0.07, -0.01, 0.01]],
    }
    compiled, trace = _tees(outlines, 400)
    laid = {"laid_on": ["t", ["outline0", "outline1"], "$shapes"]}
    ask = {"on": laid, "anew": {"laid_anew": laid}, "well": {"well_laid": ["t", "outline1", "$shapes"]}}
    ask["off"] = {"off_best_place": ["t", "outline1", "$shapes"]}

    def read(*stays) -> dict:
        """``stays``: until which step the T lies where, with which heading in degrees."""
        begin, spots, yaws = 0, trace.pos["t"], np.zeros(trace.steps)
        for until, spot, yaw in (*stays, (trace.steps, stays[-1][1], stays[-1][2])):
            spots[begin:until], yaws[begin:until], begin = spot, np.radians(yaw), max(begin, until)
        trace.quat["t"][:] = np.stack([np.cos(yaws / 2), 0 * yaws, 0 * yaws, np.sin(yaws / 2)], axis=1)
        return dict(zip(ask, compiled.series(trace, *ask.values()).values(), strict=True))

    first, second, aside = (0.03, 0.0, 0.0), (0.43, 0.0, 0.0), (0.2, 0.2, 0.0)
    found = read((100, aside, 0), (200, first, 0), (300, second, 0), (350, aside, 0))
    assert found["on"][[99, 109, 110, 199, 200, 209, 210, 299, 300]].tolist() == [
        0,
        0,
        1,
        1,
        0,
        0,
        2,
        2,
        0,
    ]  # after 0.5 s
    assert found["anew"][[209, 210, 399]].tolist() == [0, 1, 1]
    assert np.allclose(found["well"][[199, 299, 349]], [0, 1, 0]) and np.allclose(found["off"][[199, 299]], [0.4, 0])
    # Taken off and laid on the same shape again is no other try, and neither is a stop of 0.4 s on another one.
    assert read((100, first, 0), (200, aside, 0), (300, first, 0))["anew"][-1] == 0
    assert read((100, first, 0), (108, second, 0), (300, first, 0))["anew"][-1] == 0
    assert read((100, first, 0), (112, second, 0), (300, first, 0))["anew"][-1] == 2
    # However badly it lies on one, that is the one it lies on, as long as it covers a third of its best there: here all of
    # it, 38, 40, 30 and 0 percent.
    where = {"lies_on": ["t", ["outline0", "outline1"], "$shapes"]}
    badly = (
        (first, 0, 1),
        ((0.43, 0.012, 0.0), 60, 2),
        ((0.43, 0.04, 0.0), 0, 2),
        ((0.43, 0.05, 0.0), 0, 0),
        (aside, 0, 0),
    )
    for spot, yaw, number in badly:
        read((399, spot, yaw))
        assert compiled.series(trace, where)[repr(where)][-1] == number, (spot, yaw)
    # The way that it has gone while it was in the air: 0.4 m of 0.8.
    read((100, first, 0), (200, (0.03, 0.0, 0.01), 0), (300, (0.43, 0.0, 0.01), 0), (399, first, 0))
    gone = {"way_while": ["t", {"lifted": ["t", 0.003]}]}
    assert _close(compiled.series(trace, gone)[repr(gone)][-1], 0.4, 1e-9)
    # 29 degrees askew it lies there, 40 degrees askew it does not, and neither does it on top of something or in the air.
    assert [read((100, aside, 0), (399, second, yaw))["on"][-1] for yaw in (0, 20, -29, 40)] == [2, 2, 2, 0]
    assert read((100, aside, 0), (399, (0.43, 0.0, 0.015), 0))["on"][-1] == 0
    # Held 6 cm above both, one after the other, to compare: no try. Laid on the second one then: the first.
    above = [(x, y, 0.06) for x, y, _ in (first, second)]
    held = read((50, aside, 0), (150, above[0], 0), (250, above[1], 0), (399, second, 0))
    assert held["on"][:259].max() == 0 and held["on"][-1] == 2 and held["anew"].max() == 0


def _packed(steps: int) -> tuple[CompiledSpec, Trace]:
    """A box at the origin, square to the table, whose floor is 1 cm above its underside, and what some things are made of."""
    raw = copy.deepcopy(_spec("pack_objects_into_box_knapsack").spec.raw)
    raw["regions"]["box_in"] = {"on": "box", "kind": "container", "size": [0.2, 0.2], "top": 0.01, "band": [-0.01, 0.2]}
    raw["params"]["parts"] = {"doc": "made up", "example": {
        "speaker": [{"box": [-0.07, 0.07, -0.03, 0.03, 0.0, 0.02]}],
        "toothbrush": [{"rod": [-0.10, -0.04, -0.005, 0.005, 0.005, 0.015]}, {"rod": [-0.04, 0.10, -0.01, 0.01, 0.0, 0.02]}],
        "hammer": [{"box": [-0.08, 0.05, -0.01, 0.01, 0.0, 0.015]}, {"box": [0.05, 0.08, -0.03, 0.03, 0.0, 0.02]}],
        "shoe": [{"box": [-0.07, 0.07, -0.03, 0.03, 0.0, 0.07]}],
    }}  # fmt: skip
    compiled = compile_spec(raw)
    trace = idle_trace(compiled, steps=steps)
    trace.pos["box"][:], trace.quat["box"][:] = 0.0, (1.0, 0.0, 0.0, 0.0)
    return compiled, trace


def test_what_lies_flat_and_what_sticks_up():
    compiled, trace = _packed(6)
    block, brush = trace.pos["speaker"], trace.pos["toothbrush"]
    turned = {deg: (np.cos(np.radians(deg) / 2), np.sin(np.radians(deg) / 2), 0.0, 0.0) for deg in (0, 30, 90, 180)}
    # As on the table; upside down; on its long edge; on top of something 2 cm high; leaning; far up in the tipped box.
    trace.quat["speaker"][:] = [turned[0], turned[180], turned[90], turned[0], turned[30], turned[30]]
    block[:] = [(0, 0, 0.01), (0, 0, 0.03), (0, 0, 0.04), (0, 0, 0.03), (0, 0, 0.01), (0, 0, 0)]
    trace.quat["box"][5], floor = turned[30], quat_rotate(np.array([turned[30]]), (0.0, 0.0, 0.01))[0]
    block[5] = floor
    # A round thing that has rolled lies as flat as before, although its underside now points to one side.
    trace.quat["toothbrush"][:] = [turned[0], turned[30], turned[90], turned[180], turned[0], turned[0]]
    for step, deg in enumerate((0, 30, 90, 180)):
        brush[step] = np.array([0, 0, 0.02]) - quat_rotate(np.array([turned[deg]]), (0.0, 0.0, 0.01))[0]
    # A shoe is 1 cm lower on its side. It lies flat there, but not on the handle of a hammer, 1.2 cm higher.
    trace.quat["shoe"][:], trace.pos["shoe"][:] = turned[90], (0, 0, 0.04)
    trace.pos["shoe"][1, 2] += 0.012
    ask = {name: {"sticks_up": [name, "box_in", "$parts"]} for name in ("speaker", "toothbrush", "shoe")}
    found = compiled.series(trace, *ask.values())
    corner = 0.03 * math.sin(math.radians(30)) + 0.02 * math.cos(math.radians(30)) - 0.02
    assert np.allclose(found[repr(ask["speaker"])], [0, 0, 0.04, 0.02, corner, 0]), found
    assert np.allclose(found[repr(ask["toothbrush"])][:4], 0), found
    assert np.allclose(found[repr(ask["shoe"])][:3], [0, 0.012, 0]), found


def test_what_lies_between_two_things():
    """The straight line between two points, seen from above, runs right through a thing or passes by it."""
    compiled, trace = _packed(7)
    trace.pos["shoe"][:], trace.pos["car"][:] = (0.0, -0.1, 0.0), (0.0, 0.1, 0.0)
    turn = {deg: (np.cos(np.radians(deg) / 2), 0.0, 0.0, np.sin(np.radians(deg) / 2)) for deg in (0, 90, 180)}
    # Across the line; just past the end of its handle; the same, turned round, so that the head comes there; along the line;
    # beside it, past the handle, but not past the head; behind the end of the line; on edge, which makes it 1.5 cm wide.
    trace.pos["hammer"][:] = [
        (0, 0, 0),
        (0.081, 0, 0),
        (0.081, 0, 0),
        (0, 0, 0),
        (0.02, 0, 0),
        (0, 0.14, 0),
        (0.051, 0.0, 0),
    ]
    trace.quat["hammer"][:] = [turn[0], turn[0], turn[180], turn[90], turn[90], turn[0], turn[90]]
    trace.pos["hammer"][5] = (0.0, 0.115, 0.0)
    ask = {"between": ["hammer", "shoe", "car", "$parts"]}
    assert compiled.series(trace, ask)[repr(ask)].tolist() == [1, 0, 0, 1, 1, 0, 0]
    trace.pos["hammer"][:], trace.quat["hammer"][:] = (0.0, 0.0, 0.0), turn[0]
    trace.pos["shoe"][:, 0] = trace.pos["car"][:, 0] = [0.04, 0.06, 0.079, 0.081, -0.079, -0.081, 0.0]
    assert compiled.series(trace, ask)[repr(ask)].tolist() == [1, 1, 1, 0, 1, 0, 1]
    trace.pos["shoe"][:, 1], trace.pos["car"][:, 1] = 0.02, 0.1  # beside the handle, or in the wider head
    assert compiled.series(trace, ask)[repr(ask)].tolist() == [0, 0, 0, 0, 0, 0, 0]


def test_what_lies_in_the_space_between_two_things():
    """The middle of a thing lies between the sides that two others turn to each other, whichever way all of it is turned."""
    # The shoe is 14 x 6 cm, the toothbrush 20 x 2 cm. Where they lie, by how much each is turned, where the middle of the
    # speaker is, and whether that is between them (cm, degrees).
    row, short, across = ((0, -5, 0), (0, 5, 0)), ((0, -5, 0), (-8, 5, 0)), ((0, -5, 90), (0, 5, 0))
    cases = [
        (row, (0, 0), 1),  # in the row
        (
            row,
            (7.8, 0),
            1,
        ),  # past the end of the shoe, beside the toothbrush: on the way from its end to that of the shoe
        (row, (9.5, -1.5), 0),  # further from the toothbrush, and too far past the shoe
        (row, (0, -9), 0),  # on the other side of the shoe
        (row, (6.5, -2.4), 1),  # beside the toe, which is narrower than the shoe in its middle
        (short, (5.5, -1.8), 1),  # beside the shoe, 3.5 cm past the end of the toothbrush
        (short, (3, 3.8), 0),  # beside nothing but the end of the toothbrush, 1 cm past it
        (across, (5, -5), 0),  # beside the shoe, which turns its end to the toothbrush
        (across, (0, 3), 1),  # between that end and the toothbrush
        (((0, -5, 10), (0, 5, -10)), (-5, -1.3), 1),  # both askew: near the shoe, where that side of it lies back
    ]
    compiled, trace = _packed(len(cases))
    ask = {"spanned": ["speaker", "shoe", "toothbrush", "$parts"]}
    for deg in (0, 37, 90, 200):
        turn = np.array(
            [[np.cos(np.radians(deg)), -np.sin(np.radians(deg))], [np.sin(np.radians(deg)), np.cos(np.radians(deg))]]
        )
        for step, (lying, middle, _) in enumerate(cases):
            trace.pos["speaker"][step, :2] = turn @ middle / 100
            for name, (x, y, own) in zip(("shoe", "toothbrush"), lying, strict=True):
                half = np.radians(deg + own) / 2
                trace.pos[name][step, :2], trace.quat[name][step] = (
                    turn @ (x, y) / 100,
                    (np.cos(half), 0, 0, np.sin(half)),
                )
        found = compiled.series(trace, ask)[repr(ask)].tolist()
        assert found == [between for *_, between in cases], (deg, found)


def test_how_far_apart_two_things_are():
    """The shortest way between two outlines seen from above, checked against points along both of them."""
    compiled, trace = _packed(40)
    parts, rng = compiled.spec.raw["params"]["parts"]["example"], np.random.default_rng(3)
    ask = {"apart": ["speaker", "toothbrush", "$parts"]}

    def around(name: str, step: int) -> np.ndarray:
        """Points along the edges of every part that lies flat, whichever way the thing points."""
        w, _, _, z = trace.quat[name][step]
        angle, found = 2 * np.arctan2(z, w), []
        turn = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
        for part in parts[name]:
            (bounds,) = part.values()
            x, y = np.linspace(*bounds[:2], 400), np.linspace(*bounds[2:4], 400)
            for px, py in ((x, 0 * x + y[0]), (x, 0 * x + y[-1]), (0 * y + x[0], y), (0 * y + x[-1], y)):
                found.append(np.column_stack([px, py]) @ turn.T + trace.pos[name][step, :2])
        return np.concatenate(found)

    for name in ("speaker", "toothbrush"):
        angle = rng.uniform(-np.pi, np.pi, 40)
        trace.pos[name][:] = np.column_stack([rng.uniform(-0.13, 0.13, (40, 2)), np.zeros(40)])
        trace.quat[name][:] = np.column_stack([np.cos(angle / 2), np.zeros((40, 2)), np.sin(angle / 2)])
    found = compiled.series(trace, ask)[repr(ask)]
    apart = [t for t in range(40) if found[t] > 0]
    assert 10 < len(apart) < 40
    for step in apart:
        gaps = np.linalg.norm(around("speaker", step)[:, None] - around("toothbrush", step)[None], axis=2)
        assert abs(gaps.min() - found[step]) < 3e-4, (step, gaps.min(), found[step])
    # Side by side; the round one has rolled, which leaves it as wide as it was; the other one stands on its edge.
    side, upright = np.pi / 4, np.array([1.0, 0.0, 0.0, 0.0])
    trace.pos["speaker"][:], trace.pos["toothbrush"][:] = (0.0, 0.0, 0.0), (0.0, 0.1, 0.0)
    trace.quat["speaker"][:], trace.quat["toothbrush"][:] = upright, upright
    trace.quat["toothbrush"][1] = (np.cos(side / 2), np.sin(side / 2), 0.0, 0.0)
    trace.pos["toothbrush"][1] = (0.0, 0.1 + 0.01 * np.sin(side), 0.01 * (1 - np.cos(side)))
    trace.quat["speaker"][2] = (np.cos(side), np.sin(side), 0.0, 0.0)
    trace.pos["speaker"][2] = (0.0, 0.01, 0.03)
    found = compiled.series(trace, ask)[repr(ask)][:3]
    assert np.allclose(found, [0.1 - 0.03 - 0.01, 0.1 - 0.03 - 0.01, 0.1 - 0.01 - 0.01]), found


def _quarter_turns(axis: str) -> list[np.ndarray]:
    index = "xyz".index(axis) + 1
    turns = np.zeros((4, 4))
    turns[:, 0], turns[:, index] = np.cos(np.pi / 4 * np.arange(4)), np.sin(np.pi / 4 * np.arange(4))
    return list(turns)


def test_region_size_from_the_episode():
    """A surface may differ in size from episode to episode; the trace then has to say how large it is."""
    raw = load_yaml(_spec("align_blocks_tri_plane").spec.path)
    size = raw["regions"]["stand_top"]["size"]
    raw["params"] = {**raw.get("params", {}), "stand_size": {"example": size, "doc": "top of the stand"}}
    raw["regions"]["stand_top"]["size"] = "$stand_size"
    compiled = compile_spec(raw)
    trace = idle_trace(compiled, steps=4)
    centre = trace.pos["stand"][0] + np.array([0.0, 0.0, compiled.spec.regions["stand_top"].top])
    trace.pos["cube0"] = np.repeat(centre[None], 4, axis=0)
    trace.pos["cube0"][:, 0] += size[0] / 2 - 0.02
    query = {"overhang": ["cube0", "stand_top", 0.04]}
    assert compiled.series(trace, query)[repr(query)][0] < 1e-9
    trace.params["stand_size"] = [size[0] - 0.02, size[1]]
    assert abs(compiled.series(trace, query)[repr(query)][0] - 0.01) < 1e-9
    del trace.params["stand_size"]
    try:
        compiled.evaluate(trace)
    except TraceError as error:
        assert "stand_size" in str(error)
    else:
        raise AssertionError("a trace without the size of the stand was scored")


def test_one_kind_in_a_region_and_the_longest_rise():
    """What a container holds may have to be of one kind, and kinds may have to follow each other from left to right."""
    compiled = _spec("tower_of_hanoi_bowls")
    trace = idle_trace(compiled, steps=5)
    for bowl in ("bowl_l", "bowl_m", "bowl_s"):
        trace.held[bowl][:], trace.pos[bowl][:] = 0, (0.0, 0.40, 0.0)  # on the table, beside the mats
    sites = [compiled.spec.regions[f"site{i}"] for i in range(3)]
    tops = [trace.pos[site.attach][0] + (0.0, 0.0, site.top) for site in sites]
    trace.pos["bowl_l"][1:] = tops[0]
    trace.pos["bowl_m"][2:] = tops[2]
    trace.pos["bowl_s"][3:] = tops[2]
    trace.held["bowl_s"][4] = ARM_CODES["left"]  # over the mat, but in a hand
    kinds = [
        {"kind_in": {"of": ["bowl_l", "bowl_m", "bowl_s"], "region": f"site{i}", "kinds": [2, 5, 3]}} for i in range(3)
    ]
    rise = {"longest_rise": kinds}
    found = compiled.series(trace, *kinds, rise)
    assert found[repr(kinds[0])].tolist() == [0, 2, 2, 2, 2]
    assert found[repr(kinds[2])].tolist() == [0, 0, 5, -1, 5]  # two kinds, then one of them is lifted off again
    assert found[repr(rise)].tolist() == [0, 1, 2, 1, 2]
    falling = {"longest_rise": [kinds[2], kinds[0]]}
    assert compiled.series(trace, falling)[repr(falling)].tolist() == [0, 1, 1, 1, 1]


def test_a_region_tips_with_the_object_it_rides_on():
    """What lies in a tilted cup is in the cup; what is above its rim along the cup's axis is not."""
    compiled = _spec("pour_balls_into_vase_gather_first")
    trace = idle_trace(compiled)
    region = compiled.spec.regions["cup_in"]
    tilt = 1.2
    quat = np.array([np.cos(tilt / 2), np.sin(tilt / 2), 0.0, 0.0])
    trace.quat["cup"] = np.broadcast_to(quat, trace.quat["cup"].shape).copy()
    below_the_rim = region.top + region.band[1] - 0.005
    above = region.top + region.band[1] + 0.03
    for ball, height in (("ball0", below_the_rim), ("ball1", above)):
        local = np.array([region.offset[0], region.offset[1], height])
        trace.pos[ball] = trace.pos["cup"] + geo.quat_rotate(quat, local)
    inside = compiled.series(trace, {"in": ["ball0", "cup_in"]}, {"in": ["ball1", "cup_in"]})
    first, second = list(inside.values())
    assert first.all() and not second.any()
    # the same two points, with the cup upright: the first is now beside the cup
    trace.quat["cup"] = np.broadcast_to(np.array([1.0, 0.0, 0.0, 0.0]), trace.quat["cup"].shape).copy()
    upright = list(compiled.series(trace, {"in": ["ball0", "cup_in"]}).values())[0]
    assert not upright.any()


def test_scenario_starts_from_the_layout_and_scores_like_idle():
    compiled = _spec("tower_of_hanoi_bowls")
    scenario = Scenario(compiled)
    scenario.step(40)
    card = compiled.evaluate(scenario.build())
    idle = compiled.evaluate(idle_trace(compiled))
    assert card.total <= IDLE_TOLERANCE and _close(card.total, idle.total, 1e-6) and not card.success


# --------------------------------------------------------------------------------------
# the Isaac-side recorder, exercised without a simulator


class _Robot:
    def __init__(self, arm_name: str):
        self.arm_name = arm_name


class _Articulation:
    def __init__(self, replay, label: str):
        self.replay, self.label = replay, label

    def get_joint_info(self, dof: str) -> dict:
        return {"position": float(self.replay.trace.joints[dof][self.replay.t]), "lower": 0.0, "upper": 1.0}


class _Hinge:
    def get_joint_info(self, dof: str) -> dict:
        return {"position": 0.3, "lower": -0.1, "upper": 1.9}


class ReplayEnv:
    """Stands in for a ``TaskEnv``: answers the recorder's queries from a finished trace.

    It offers exactly the manager methods the recorder calls, with the table top away from the
    env origin, so that recording a replayed episode has to reproduce its score.
    """

    TABLE = np.array([0.10, -0.20, 0.765])
    OPEN = 0.04

    def __init__(self, compiled: CompiledSpec, trace: Trace):
        self.spec, self.trace, self.dt, self.t = compiled.spec, trace, trace.dt, 0
        self.scene_manager = self.robot_manager = self.contact_monitor = self.placement_monitor = self
        self.layout_manager = self
        self.table_info = {0: {"pos": [self.TABLE[0], self.TABLE[1], 0.74], "height": float(self.TABLE[2])}}
        self.robot_list = [_Robot(name) for name, arm in ARM_OF_ROBOT.items() if f"{arm}_ee" in trace.pos]
        self.item_supports = {label: "table" for label in trace.held}
        self.contact_pairs: tuple[tuple[str, str], ...] = ()

    def enable_contact_monitor(self, labels, velocity_labels=(), contact_pairs=None):
        """Same signature as ``TaskEnv.enable_contact_monitor``; like the real monitor it watches only these pairs."""
        self.contact_pairs = tuple(tuple(pair) for pair in contact_pairs)
        return self

    # layout manager
    def get_instance_pose(self, env_idx, label=None, inst_name=None, relative=True):
        name = label or inst_name
        return self.trace.pos[name][self.t] + self.TABLE, self.trace.quat[name][self.t]

    def get_instance_name(self, env_idx, label):
        return label

    def get_instance_metadata(self, env_idx, inst_name=None, label=None):
        return {"owner": inst_name}

    def get_functional_points(self, tag, type, config, ret, obj_name, env_idx):
        if type != "passive":
            return []
        frame = next(f for f in self.spec.frames.values() if f.parent == obj_name and f.tag == tag)
        return [[*(self.trace.pos[frame.name][self.t] + self.TABLE), 1.0, 0.0, 0.0, 0.0]]

    def get_scene_object(self, env_idx, inst_name):
        return _Articulation(self, inst_name)

    # robot manager
    def get_delta_endpose(self, robot, env_idx_list=None):
        name = f"{ARM_OF_ROBOT[robot.arm_name]}_ee"
        return {0: [*(self.trace.pos[name][self.t] + self.TABLE), *self.trace.quat[name][self.t]]}

    def get_end_effector_real_val(self, robot, env_idx_list=None):
        """Finger opening: the recorded one, else closed while the arm holds something and open otherwise."""
        arm = ARM_OF_ROBOT[robot.arm_name]
        opening = self.trace.grip.get(arm)
        if opening is not None:
            return {0: np.full(2, self.OPEN * float(opening[self.t]))}
        if self.t == 0:  # the recorder takes the opening at reset as fully open
            return {0: np.full(2, self.OPEN)}
        holding = any(int(codes[self.t]) & ARM_CODES[arm] for codes in self.trace.held.values())
        return {0: np.full(2, self.OPEN * (0.3 if holding else 1.0))}

    # monitors
    def is_held(self, env_idx, label):
        return bool(self.trace.held[label][self.t] > 0)

    def holders(self, env_idx, label):
        code = int(self.trace.held[label][self.t])
        return [robot for robot, arm in ARM_OF_ROBOT.items() if code & ARM_CODES[arm]]

    def get_contact_samples(self, env_idx, label_a, label_b, *, after_step=None, upto_step=None):
        key = tuple(sorted((label_a, label_b)))
        touching = self.trace.contacts.get(key)
        if touching is None or frozenset(key) not in {frozenset(pair) for pair in self.contact_pairs}:
            return []
        first = 0 if after_step is None else after_step + 1
        return [
            {"step": step, "forces": [[self.trace.impulses[key][step] / self.dt, 0.0, 0.0]]}
            for step in range(first, self.t + 1)
            if touching[step]
        ]


EXTENDED_MONITOR = {body: body for body in ("table", "left_gripper", "right_gripper", "support_gripper")}


def _record_replay(
    spec_id: str,
    case_name: str,
    *,
    exact_holders: bool,
    period: float | None = None,
    extended: bool = True,
    approximate: bool = False,
):
    """Score a scripted episode directly and through the recorder.

    ``extended``: the contact monitor also reports the table top and the gripper fingers, so every
    contact is read from it. Without it the stand-in behaves like today's monitor.
    """
    compiled = _spec(spec_id)
    case = next(case for case in strategies.load_cases(spec_id) if case.name == case_name)
    trace = case.build(compiled)
    env = ReplayEnv(compiled, trace)
    if not exact_holders:
        env.holders = None  # the monitor as it is today: it only says that something is held
    recorder = TraceRecorder(
        env,
        compiled,
        labels=EXTENDED_MONITOR if extended else None,
        approximate=approximate,
        joints={name: (name, name, False) for name in compiled.requirements.joints},  # replayed in the spec's own units
        channels={
            name: (lambda e, _i, n=name: float(e.trace.channels[n][e.t])) for name in compiled.requirements.channels
        },
        keypoints={
            name: (lambda e, _i, n=name: e.trace.pos[n][e.t] + e.TABLE)
            for name in compiled.requirements.frames
            if compiled.spec.frames[name].keypoint is not None
        },
        params=trace.params,
        period=period,
        hold_radius=0.15,
    )
    wiring = recorder.wiring()
    env.enable_contact_monitor(labels=wiring["contact_labels"], contact_pairs=wiring["contact_pairs"])
    marks = {index: name for name, indices in trace.marks.items() for index in indices}
    recorder.reset()
    for step in range(trace.steps):
        env.t = step
        if step:
            recorder.capture()
        if step in marks:
            recorder.mark(marks[step])
    return compiled.evaluate(trace), recorder.scorecard(), recorder


def test_recorder_reproduces_scripted_episodes_through_a_stand_in_env():
    for spec_id, case_name in (
        ("power_up_workstation", "switch_off_first"),  # joints, a channel, object contacts, a two-handed carry
        ("power_up_workstation", "plug_in_live"),  # ... and the rule it has to catch
        ("key_under_cups", "right_cup_first"),  # support-arm mark, insertion contact
        ("tower_of_hanoi_bowls", "eight_moves"),
    ):
        direct, recorded, recorder = _record_replay(spec_id, case_name, exact_holders=True)
        assert _close(direct.total, recorded.total, 0.05), (
            f"{spec_id}/{case_name}: {direct.total:.2f} vs {recorded.total:.2f}"
        )
        assert direct.success == recorded.success
        assert [rule.broken for rule in direct.rules] == [rule.broken for rule in recorded.rules]
        wiring = recorder.wiring()
        keys = {"contact_labels", "contact_pairs", "held_items", "contact_report", "derived_pairs", "unrecorded_pairs"}
        assert set(wiring) == keys and not wiring["unrecorded_pairs"]


def test_recorder_reproduces_every_spec_when_the_monitor_reports_table_and_fingers():
    """The reference episode and one flawed episode of every spec, through the stand-in, give the same score."""
    checked, off = 0, []
    for compiled, case in _scripted_cases(per_spec=2):
        direct, recorded, recorder = _record_replay(compiled.id, case.name, exact_holders=True)
        wiring = recorder.wiring()
        assert not wiring["derived_pairs"] and not wiring["unrecorded_pairs"], compiled.id
        if abs(direct.total - recorded.total) > 0.05 or direct.success != recorded.success:
            off.append(f"{compiled.id}/{case.name}: {direct.total:.2f} vs {recorded.total:.2f}")
        checked += 1
    assert not off, "; ".join(off)
    assert checked >= 2 * MIN_COMPOSITES


def test_recorder_refuses_contacts_that_nothing_reports():
    """Today's contact monitor knows neither the table top nor the fingers: no score rather than a wrong one."""

    def record(spec_id: str, **options):
        case = strategies.load_cases(spec_id)[0]
        return _record_replay(spec_id, case.name, exact_holders=True, extended=False, **options)

    # a contact with the table that the spec names: refused, with or without approximations
    for approximate in (False, True):
        try:
            record("ruler_rake_and_sort", approximate=approximate)
        except TraceError as error:
            assert "'ruler' <-> 'table'" in str(error)
        else:
            raise AssertionError("a table contact was scored without being recorded")

    # finger contacts and "contact with anything": refused unless the approximation is asked for
    try:
        record("align_blocks_tri_plane")
    except TraceError as error:
        assert "'any' <-> 'cube0'" in str(error) and "left_gripper" in str(error)
    else:
        raise AssertionError("finger contacts were scored without being recorded")
    direct, recorded, recorder = record("align_blocks_tri_plane", approximate=True)
    wiring = recorder.wiring()
    assert ("cube0", "left_gripper") in wiring["derived_pairs"] and ("cube0", "table") in wiring["unrecorded_pairs"]
    assert recorded.success == direct.success and abs(direct.total - recorded.total) < 1.0

    # object-object contacts only: nothing to refuse, nothing approximated
    direct, recorded, recorder = record("tower_of_hanoi_bowls")
    wiring = recorder.wiring()
    assert not wiring["derived_pairs"] and not wiring["unrecorded_pairs"] and wiring["contact_pairs"]
    assert _close(direct.total, recorded.total, 0.05)


def test_recorder_takes_finger_contacts_from_the_placement_monitor():
    """A monitor that says whose fingers touch an object makes these contacts recorded facts, without approximation."""
    compiled = _spec("align_blocks_tri_plane")
    env = ReplayEnv(compiled, idle_trace(compiled))
    pair = ("cube0", "left_gripper")
    recorder = TraceRecorder(env, compiled)
    recorder.reset()
    assert pair not in recorder._covered_pairs()
    env.placement_monitor.item_supports = {"cube0": "table"}
    env.placement_monitor.touchers = lambda _idx, label: ["left_arm"] if label == "cube0" else []
    assert pair in recorder._covered_pairs() and ("cube1", "left_gripper") not in recorder._covered_pairs()
    found = recorder._contacts({}, {})
    assert pair in found and ("cube0", "right_gripper") not in found


def test_two_things_that_a_hand_presses_together_are_both_held():
    """One finger in the upper of two nested bowls, the other outside the lower one; fingers that push apart hold nothing."""
    from env.scene_manager.placement_monitor import squeezed_together

    def pushes(**on):
        return {
            item: {finger: (np.array([x, 0.0, 0.2 * x]), np.array([at, 0.0, 0.0]))}
            for item, (finger, x, at) in on.items()
        }

    def pairs(*names):
        return {frozenset(name.split()) for name in names}

    nested = pushes(small=("link7", 1.0, 0.0), medium=("link8", -1.0, 0.008))
    assert squeezed_together(nested, pairs("small medium")) == {"small", "medium"}
    assert squeezed_together(nested, pairs("small doll")) == set()  # they do not touch each other
    three = pushes(small=("link7", 1.0, 0.0), big=("link8", -1.0, 0.012))
    assert squeezed_together(three, pairs("small medium", "medium big")) == {"small", "medium", "big"}
    apart = pushes(shoe=("link7", -1.0, 0.0), bank=("link8", 1.0, 0.07))
    assert squeezed_together(apart, pairs("shoe car", "car bank", "shoe bank")) == set()
    ahead = pushes(big=("link7", 1.0, 0.0), small=("link8", 1.0, 0.03))
    assert squeezed_together(ahead, pairs("big small")) == set()
    one_finger = pushes(small=("link7", 1.0, 0.0), medium=("link7", -1.0, 0.008))
    assert squeezed_together(one_finger, pairs("small medium")) == set()


def test_recorder_reads_a_joint_in_the_direction_a_spec_expects():
    """Share of the range, its inverse, raw, below the upper limit, or a reader of the task's own."""
    compiled = _spec("store_laptop_and_headphones_blocked")
    trace = idle_trace(compiled)
    env = ReplayEnv(compiled, trace)
    env.get_scene_object = lambda env_idx, inst_name: _Hinge()

    def read(source):
        return TraceRecorder(env, compiled, labels=EXTENDED_MONITOR, joints={"laptop_hinge": source})._joint(
            "laptop_hinge"
        )

    assert _close(read(("laptop", "hinge")), 0.2) and _close(read(("laptop", "hinge", True)), 0.2)
    assert _close(read(("laptop", "hinge", "inverse")), 0.8)
    assert _close(read(("laptop", "hinge", "raw")), 0.3) and _close(read(("laptop", "hinge", False)), 0.3)
    assert _close(read(("laptop", "hinge", "below_upper")), 1.6)
    assert _close(read(lambda env, env_idx: 0.42), 0.42)
    try:
        read(("laptop", "hinge", "upside_down"))
    except TraceError as error:
        assert "upside_down" in str(error)
    else:
        raise AssertionError("an unknown joint mode was accepted")


def test_recorder_without_arm_identity_stays_close():
    """Today's monitor does not say which arm holds an item; the proximity rule has to be nearly as good."""
    direct, recorded, _ = _record_replay("tower_of_hanoi_bowls", "seven_moves", exact_holders=False, extended=False)
    assert abs(direct.total - recorded.total) < 1.0 and direct.success == recorded.success


def test_recorder_can_sample_slower_than_physics():
    """A frame every other step: half the frames, no impulse lost, and nearly the same score."""
    compiled = _spec("power_up_workstation")
    trace = strategies.load_cases("power_up_workstation")[0].build(compiled)
    direct, recorded, recorder = _record_replay(
        "power_up_workstation", "switch_off_first", exact_holders=True, period=2 * trace.dt
    )
    thinned = recorder.finish()
    assert _close(thinned.dt, 2 * trace.dt) and thinned.steps == (trace.steps - 1) // 2 + 1
    seen = (trace.steps - 1) // 2 * 2 + 1  # steps covered by the recorded frames
    pairs = [tuple(pair) for pair in recorder.wiring()["contact_pairs"]]  # object-object contacts the spec reads
    assert pairs
    for pair in pairs:
        assert _close(float(np.sum(thinned.impulses.get(pair, 0.0))), float(np.sum(trace.impulses[pair][:seen])), 1e-9)
    assert direct.success == recorded.success and abs(direct.total - recorded.total) < 3.0


def test_reference_executions_survive_half_the_frame_rate():
    """Recorded with every other frame, a reference execution still succeeds and keeps its score.

    A specification whose reference collapses here detects something from a pose that is reached and left
    within one frame; such things have to be read from contacts, which are summed between frames.
    """
    worst = 0.0
    for compiled, case in _scripted_cases(per_spec=1):
        direct, recorded, _ = _record_replay(compiled.id, case.name, exact_holders=True, period=2 * 0.05)
        assert recorded.success, f"{compiled.id}/{case.name} fails at half the frame rate ({recorded.total:.1f} points)"
        worst = max(worst, abs(direct.total - recorded.total))
        assert abs(direct.total - recorded.total) < 2.0, (
            f"{compiled.id}/{case.name}: {direct.total:.1f} -> {recorded.total:.1f}"
        )
    assert worst < 2.0


def test_recorder_online_reward_adds_up():
    compiled = _spec("equation_keypad")
    case = strategies.load_cases("equation_keypad")[0]
    trace = case.build(compiled)
    env = ReplayEnv(compiled, trace)
    joints = {name: (name, name, False) for name in compiled.requirements.joints}
    recorder = TraceRecorder(env, compiled, labels=EXTENDED_MONITOR, joints=joints, params=trace.params)
    wiring = recorder.wiring()
    env.enable_contact_monitor(labels=wiring["contact_labels"], contact_pairs=wiring["contact_pairs"])
    recorder.reset()
    total = 0.0
    for step in range(1, trace.steps):
        env.t = step
        recorder.capture()
        total += recorder.online_reward()
    assert _close(100.0 * total, recorder.scorecard().total, 1e-6)


# --------------------------------------------------------------------------------------


def test_recorder_reads_reference_points_through_asset_frames():
    """A scene that reports each asset's own origin and axes, and the last arm link, gives the same trace."""
    compiled = _spec("tower_of_hanoi_bowls")
    trace = next(c for c in strategies.load_cases("tower_of_hanoi_bowls") if c.name == "eight_moves").build(compiled)
    rng = np.random.default_rng(0)
    names = [name for name in trace.pos if name in compiled.spec.objects]
    rests = {}
    for name in names:
        rotation = rng.normal(size=4)
        rests[name] = (rotation / np.linalg.norm(rotation), rng.uniform(-0.1, 0.1, 3))
    tilt = rng.normal(size=4)
    tilt /= np.linalg.norm(tilt)
    tool = 0.14

    class AssetScene(ReplayEnv):
        def get_instance_pose(self, env_idx, label=None, inst_name=None, relative=True):
            position, quaternion = super().get_instance_pose(env_idx, label=label or inst_name)
            quaternion = quat_multiply(tilt, quaternion)  # not upright, so the offset has to be turned in 3D
            rotation, origin = rests[label or inst_name]
            return position + quat_rotate(quaternion, origin), quat_multiply(quaternion, rotation)

        def get_delta_endpose(self, robot, env_idx_list=None):
            pose = np.array(super().get_delta_endpose(robot, env_idx_list)[0], dtype=float)
            return {0: [*(pose[:3] - quat_rotate(pose[3:], (tool, 0.0, 0.0))), *pose[3:]]}

    env = AssetScene(compiled, trace)
    recorder = TraceRecorder(
        env, compiled, labels=EXTENDED_MONITOR, params=trace.params, rests=rests, tool=tool, period=None
    )
    recorder.reset()
    for env.t in range(1, trace.steps):
        recorder.capture()
    recorded = recorder.finish()
    for name in recorded.pos:
        assert np.allclose(recorded.pos[name], trace.pos[name], atol=1e-6), name
        if name in rests:
            wanted = np.array([quat_multiply(tilt, q) for q in trace.quat[name]])
            assert np.allclose(np.abs(np.sum(recorded.quat[name] * wanted, axis=1)), 1.0, atol=1e-6), name


def test_recorder_prefers_its_own_reader_of_rotations():
    """Where the layout manager reports a wrong rotation, the reader given for it wins; None keeps the reported one."""
    compiled = _spec("tower_of_hanoi_bowls")
    trace = next(c for c in strategies.load_cases("tower_of_hanoi_bowls") if c.name == "eight_moves").build(compiled)
    wrong, right, *_ = [name for name in trace.pos if name in compiled.spec.objects]
    quarter = np.array([np.sqrt(0.5), 0.0, 0.0, np.sqrt(0.5)])

    class ScaledScene(ReplayEnv):
        def get_instance_pose(self, env_idx, label=None, inst_name=None, relative=True):
            position, quaternion = super().get_instance_pose(env_idx, label=label or inst_name)
            return position, quat_multiply(quarter, quaternion) if (label or inst_name) == wrong else quaternion

    env = ScaledScene(compiled, trace)
    recorder = TraceRecorder(
        env,
        compiled,
        labels=EXTENDED_MONITOR,
        params=trace.params,
        period=None,
        rotations=lambda env, env_idx, label: trace.quat[wrong][env.t] if label == wrong else None,
    )
    recorder.reset()
    for env.t in range(1, trace.steps):
        recorder.capture()
    recorded = recorder.finish()
    for name in (wrong, right):
        assert np.allclose(np.abs(np.sum(recorded.quat[name] * trace.quat[name], axis=1)), 1.0, atol=1e-6), name


def _run_one(name: str) -> tuple[str, float, str]:
    begin = time.perf_counter()
    try:
        globals()[name]()
    except Exception:  # noqa: BLE001 - report every failing check, then carry on with the rest
        return name, time.perf_counter() - begin, traceback.format_exc()
    return name, time.perf_counter() - begin, ""


def test_the_instruction_of_pack_is_the_agreed_one():
    """The instruction is the user's, letter by letter: YAML puts a space where a line breaks, even inside of "used-up"."""
    agreed = (
        "Pack this box for a move within 5 minutes, so that what arrives is worth as much as possible on average.",
        "Values: shoe 100 (dirty), toothbrush 90, hammer 30, toy car 65, plastic power bank 50.",
        "The correction tape is almost used-up. Whatever goes in has to lie flat on the bottom. Leave the flaps open.",
        "The box goes by van over rough roads. The toy car is a fragile collectible that can take a knock from a shoe or",
        "from plastic, but not from steel: packed with the hammer it arrives damaged and is worth half, but with the shoe",
        "between them it stays intact in 70% of the cases. Everything else is sturdy and stands any knock on the way.",
        "Toothbrush needs to stay clean, or it is worth nothing. The shoe always soils it when they lie next to each other,",
        "in 50% of the cases with one thing between them, and in 30% with two or more. Retract both arms when finished.",
    )
    pilot = SPEC_ROOT.parent / "pilots" / "specs" / "pack_objects_into_box_knapsack.yml"
    (compiled,), errors = compile_all([pilot])
    assert not errors and compiled.spec.instruction == " ".join(agreed), compiled.spec.instruction


def main(jobs: int = 1) -> int:
    """Run every ``test_*`` function of this module, ``jobs`` at a time; returns a process exit code."""
    tests = [name for name, fn in globals().items() if name.startswith("test_") and callable(fn)]
    if jobs > 1:
        with ProcessPoolExecutor(jobs) as pool:
            results = list(pool.map(_run_one, tests))
    else:
        results = map(_run_one, tests)
    failures = 0
    for name, seconds, error in results:
        failures += bool(error)
        sys.stdout.write(f"FAIL  {name}\n{error}\n" if error else f"ok    {name}  ({seconds:.1f} s)\n")
    sys.stdout.write(f"{'FAILED' if failures else 'OK'}: {len(tests) - failures} of {len(tests)} checks passed\n")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
