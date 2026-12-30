# KATA on one page

KATA scores how a robot carried out a task, not only what the scene looks like at the end. An episode is recorded as a
trace (poses, who holds what, contacts, channels such as the water level). One file per task,
`task/RoboDojo/next_gen/pilots/specs/<pilot>.yml`, says what is measured in it and when. The compiler checks the file and
makes an evaluator of it, which gives a verdict, five scores and a reward for every step.

This is the version after the user's notes of 28 December 2026. The one before it is in commit `8847b41`.

## The score

| | Question | Share | Counts |
| :-- | :-- | --: | :-- |
| **S**taging | Was the scene prepared before the step that depends on it? | 15 | after a pass |
| **C**are | Was anything knocked over, spilled or spoiled on the way? | 10 | after a pass |
| **O**utcome | Is the final scene right? | 40 | always |
| **P**lan | Was the best of the options the scene offers chosen? | 20 | always, but in align only after a pass |
| **E**conomy | How much did it take, compared with the best plan? | 15 | after a pass |

Each pilot has one measurement per letter, a number between 0 and 1. The score is the sum of share times number.

- **Critical steps decide.** Each task names the measurements that decide about a pass; the others count only after it.
  So no failed run can beat a passed one:

  | | Critical | A failed run gets | A passed run gets |
  | :-- | :-- | :-- | :-- |
  | pour, push T, pack, bowls | outcome and plan | less than 60 | 60 to 100 |
  | align | outcome | less than 40 | 40 to 100 |

  So the right choice, badly carried out, gets more than the wrong one: in pour 46 to 58 points against 40 at most. In align a
  straight row on the wrong surface is still a straight row, which is what the instruction asks for first: it passes, with 77
  points at most.
- **Doing nothing is worth nothing.** Outcome is the share of the way from the untouched scene to the best result this
  scene allows. A tenth of it waits until both arms are back.
- **A choice is compared with the best one of this scene**, which is found by going through all options with the true
  poses, sizes and weights. The robot has to find it from the pictures and the instruction.
- **There need not be a perfect result.** In pour and push T no option reaches the goal. The options are ranked by how far
  they miss it, and the best result is the smallest miss that is possible.
- **Chance is counted, not thrown.** In pack the instruction says how often a thing arrives spoiled. What counts is the average,
  so the same box always gets the same points.
- **A reset starts a new attempt.** The last attempt counts, and the score of the one before is shown beside it. What the
  robot could learn before the reset, for example how much liquid the bottle holds, still counts as known after it.
- **The reward of a step** is the change of the score in it. It follows the critical measurements all the way, adds the
  points of the others at the moment of the pass, and takes them back if the pass is lost.
- **An arm is retracted** when its hand is no more than 15 cm further forward or further in than it started, and no more than
  5 cm lower. Further back, further out or higher up is fine, and every 2 cm further back make up for 3 cm further in or
  lower down: an arm drawn straight back from the middle of the table is out of the way. A hand that is still just above what it
  put down is not, even if that lies right in front of its base.

## The 25 measurements

| | Align | Pour | Push T | Pack | Bowls |
| :-- | :-- | :-- | :-- | :-- | :-- |
| **S** | the small blocks stand a little over the line of the two big ones when the ruler meets the first block, once all four are on one surface | the bottle had run dry before the first block went in, now or before the reset, so the shortage could be known | the block that lay across the smaller shape has left that place | the toothbrush never touched the dirty shoe | no bowl was let go on top of a doll |
| **C** | height a block fell | liquid spilled | how far a block that already lay on a red shape was shoved by another one | how far the toy car fell, or was shoved by the hammer | how far a doll or bowl leaned |
| **O** | all four blocks on one surface, and how straight their row is | distance of the water from the line, over both mugs, by eye or by the amounts | unmatched area, over both red shapes | what the things that lie flat on the bottom are worth on arrival, on average over what can happen on the road | bowls that rest steadily on each other, dolls on the mats, any mats |
| **P** | the surface that needs the least weight moved | blocks in the water that make up for what is missing as closely as anything can | the pair of blocks that leaves the least unmatched, or whatever leaves no more than that pair may | the things and the order that are worth most on arrival, on average | dolls on the right mats: those they have in a complete row |
| **E** | weight moved between surfaces | pick-ups of blocks | distance pushed | pick-ups | grasps |

Limits, reasons and the score of every execution we could think of are in `docs/pilots/<pilot>/design.md`, section
"Scoring".

## Try it

```bash
PY=~/anaconda3/envs/dojo6/bin/python; export PYTHONPATH=.
$PY -m kata selfcheck                                    # the parts of KATA against known answers
$PY -m task.RoboDojo.next_gen.pilots.run                 # every execution of the five pilots, on paper
$PY -m task.RoboDojo.next_gen.pilots.seeds push_T_two_targets --seeds 60 --table   # the same over many scenes
```

After a change in a spec, the last two show at once which scores and verdicts move. To score a run of your own in the
simulator, see `docs/agents.md`, `--agent none`.

## What it cannot do yet

- **It needs the simulator's true state.** Poses, contacts and the water level come from Isaac Sim, not from the cameras.
- **It measures what somebody thought of.** Executions nobody listed are scored by the same rules, but no one has checked
  that the result is fair. The rounds of reviews were meant to find such cases, and each round found some.
- **Pour's level has two readings.** The simulator's water can be squeezed, which real water cannot: where a small and the big
  block were put into standing water, the surface looks 2 to 7 mm lower than the amounts say. In either mug the reading that is
  closer to the line counts. Which blocks are the right ones is judged by the amounts. In 8 of the 50 scenes the eye can hardly
  tell them from one small block more; whether these scenes stay is still open.
- **The reward for every step has not been used for training.** It adds up to the score; whether a policy learns from it
  has not been tried.

The parts of KATA and all its ways to measure are described in `docs/next_gen/02_scope_framework.md`, which was written
for the draft before the simulator was used; where the two differ, the specs of the pilots count.
