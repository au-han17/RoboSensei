# Scripted strategies

One file per process spec: `strategies/<spec id>.py` scripts a few complete episodes for
`specs/**/<spec id>.yml` and states what the evaluator must say about each of them.

Compiling a spec proves that it is well formed. It does not prove that the spec measures the right
thing. Two properties need an episode:

- **Attainable.** A correct execution reaches full marks. If the best possible episode stops at 88,
  some metric asks for something the task does not allow.
- **Discriminating.** A named mistake costs points on the axis that is supposed to see it, in
  particular a mistake that leaves the terminal state untouched.

The episodes are kinematic scripts, not simulations. They show what the evaluator computes from a
given process. They do not show that a robot can produce that process.

```bash
python -m env.process_eval strategies                      # every spec that has a file
python -m env.process_eval strategies breakfast_service    # one spec
python -m env.process_eval strategies breakfast_service --detail   # full scorecard per episode
```

## What a file looks like

```python
from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario


def seven_moves(compiled):
    s = Scenario(compiled)  # objects start where the spec's layout puts them
    s.step(4)
    s.carry("right", "bowl_s", s.region("site2") + [0.0, 0.0, 0.02])
    ...
    s.go_home()
    s.step(6)
    return s.build()  # a Trace


CASES = [
    Case("seven_moves", seven_moves, "moves the tower in the minimum of seven moves", success=True),
    Case(
        "eight_moves",
        eight_moves,
        "same tower, one detour",
        success=True,
        high=97,
        axes={"plan": (0.7, 0.95), "outcome": (1.0, 1.0)},
    ),
    Case(
        "medium_into_small",
        medium_into_small,
        "puts the medium bowl into the small one",
        success=False,
        high=10,
        breaks=("never_larger_into_smaller",),
    ),
]
```

The first case is the **reference execution**: it has to succeed and score at least 99. Every other
case has to score at least half a point below it, unless it is marked `equal=True`: a different
execution that is just as good (another optimal order, the mirrored choice), which has to succeed
and reach 99 as well. A `Case` states:

| Field | Meaning |
| :-- | :-- |
| `name`, `doc` | short label, and one line saying what the policy does (shown in the result tables) |
| `success` | the success bit the evaluator must return |
| `low`, `high` | range the SCOPE total must fall in |
| `breaks` | the process rules the episode breaks; exactly these, no others |
| `axes` | optional ranges per axis, e.g. `{"plan": (0.0, 0.3)}`: where the mistake has to show |
| `equal` | `True` for an execution that is as good as the reference in a different way |

Which cases to write, besides the reference:

1. **Same terminal state, worse process.** The episode succeeds, the outcome axis stays at 1.0, and
   the plan, staging or economy axis drops. This is the case a terminal-state check cannot see.
2. **A broken rule**, if the spec has rules: the forbidden shortcut. `success=False`, `breaks=(...)`.
3. **A plausible failure**: a wrong result that looks similar (a wrong note, a swapped colour).

## Scenario

`Scenario(compiled, dt=0.05, params=None, start=None)` starts from the spec's nominal layout with
both arms at home. Positions are in the table frame: origin at the centre of the table top, x to the
robot's right, y away from the robot, z up, metres. Quaternions are `w, x, y, z`.

| Call | Effect |
| :-- | :-- |
| `s.pos[name]`, `s.quat[name]` | current pose of an object, an end-effector (`left_ee`, `right_ee`, `support_ee`) or a deformable keypoint; assign to change it |
| `s.region(name, above=0.0)` | centre of a region's surface right now |
| `s.step(n, contacts=None)` | record `n` control steps of the current state |
| `s.move(targets, steps, lift=0.0, contacts=None, joints=None)` | straight-line motion of several entities at once; `joints` are driven over the same steps |
| `s.reach(arm, point, steps, above=0.10)` | bring an end-effector over a point |
| `s.grasp(arm, item)` / `s.release(item)` | start and end a hold; a second `grasp` by the other arm makes it a two-handed hold |
| `s.carry(arm, item, goal, steps, lift=0.08, quat=None, release=True)` | pick, set down at `goal`, let go |
| `s.joint(name, value, steps)` / `s.press(name)` | articulation joints and spring buttons |
| `s.channel(name, value)` | a quantity the recorder supplies (fluid level, power state) |
| `s.mark(name)` | an external event (`{mark: name}`): the demonstration ended, the opponent moved |
| `s.go_home()` | both arms back to their start |
| `s.build()` | the finished `Trace` |

Things that are easy to miss:

- **Contacts are declared, not derived.** A signal that reads `contact` or `impulse` sees a pair
  only in the steps that list it: `contacts={("ruler", "cube0"): 0.02}` (the number is the impulse).
  Bodies are object names, `left_gripper`, `right_gripper`, `support_gripper`, `table`, `ground`.
- **Holds are tracked by `grasp`/`release`**, not by contacts. `carry` does both.
- **Regions have a height band.** An entity is in a region when it is over the footprint and its
  height above the region surface lies in `band` (default -3 cm to +15 cm). Put objects at
  `s.region(name) + [0, 0, 0.02]`, not at the parent's origin.
- **Frames with an offset follow their parent**, rotation included. Tilting a bottle moves its
  spout. Keypoints of a garment are scripted like objects.
- **Orientation is set instantly**: `s.quat[item] = ...` or `carry(..., quat=...)`.
- **Things that happen by themselves** (a toaster timer, a belt, a filling cup) are easiest as a
  subclass that overrides `step`; see `breakfast_service.py` and `conveyor_triage.py`.
- **Two arms at once**: one `move` with targets for both arms, see `power_up_workstation.py`.
- `Scenario(compiled, start={"car0": (x, y, z)})` overrides starting positions, `params=` the
  episode parameters (default: each parameter's `example`).

## How the score reacts

- A metric sampled `at` an event is 0 until the event fires. If a staging metric reads 0, the event
  did not fire.
- Outcome metrics without `at` measure the share of the initial gap that was closed.
- Economy metrics with `to:` are 0 until that interval closes. An unfinished job has no economy.
- Other economy and care metrics are multiplied by the share of stages completed, so an idle
  episode cannot collect points for being careful.
- A plan metric of kind `regret` is `progress x (1 - regret)` of its decision.
- A rule accumulates the seconds its `never` signal holds. The outcome axis is multiplied by
  `1 - seconds / budget`; beyond `grace` seconds the rule is broken and the episode cannot succeed.
- Success needs every `success.all` signal at the last step, every `success.events` event, every
  `success.decisions` bar, and no broken rule.

## Finding out why a number is what it is

```python
from env.process_eval.compiler import compile_spec

compiled = compile_spec("task/RoboDojo/next_gen/specs/composite/breakfast_service.yml")
trace = work_while_it_toasts(compiled)
card = compiled.evaluate(trace)
card.format()  # every metric, decision, rule and stage
compiled.event_times(trace)  # step at which each event and stage fired
compiled.series(trace, "n_loaded", {"dist": ["left_ee", "toaster"]})  # whole series of signals
compiled.probe(trace, ["poured", "served"])  # named signals at the last step
```

`python -m env.process_eval describe <spec id>` prints what a spec compiles to, and
`python -m env.process_eval vocab` lists every signal operator, oracle and metric primitive.

When the reference execution cannot reach full marks, the spec is wrong, not the script: a metric
sampled at the wrong instant, a lower bound that measures something else than the metric, a
tolerance tighter than the task allows. Fix the spec and say why.
