# KATA on one page

KATA scores how a robot carried out a task, not only what the scene looks like at the end. An episode is recorded as a
trace (poses, who holds what, contacts, channels such as the water level). One file per task,
`task/RoboDojo/next_gen/pilots/specs/<pilot>.yml`, says what is measured in it and when. The compiler checks the file and
makes an evaluator of it, which gives a verdict, five scores and a reward for every step.

## The score

| | Question | Share |
| :-- | :-- | --: |
| **S**taging | Was the scene prepared before the step that depends on it? | 15 |
| **C**are | Was anything knocked over, spilled or spoiled on the way? | 10 |
| **O**utcome | Is the final scene right? | 40 |
| **P**lan | Was the best of the options the scene offers chosen? | 20 |
| **E**conomy | How much did it take, compared with the best plan? | 15 |

Each pilot has one measurement per letter, a number between 0 and 1. The score is the sum of share times number.

- **The verdict is separate.** "Pass" is a list of conditions that all have to hold at the end, and no rule may be broken.
  It does not follow from the score: a failed run can have 97 points and a passed one 85. This is open question 4 in
  `PROGRESS.md`.
- **Doing nothing is worth nothing.** Care and economy count only in proportion to the stages that were reached, so a
  robot that never moves gets 0 and not the points for having spilled nothing.
- **A choice is compared with the best one of this scene**, which is found by going through all options with the true
  poses, sizes and weights. The robot has to find it from the pictures and the instruction.

## The 25 measurements

| | Align | Pour | Push T | Pack | Bowls |
| :-- | :-- | :-- | :-- | :-- | :-- |
| **S** | blocks gathered when the ruler began its last push | the bottle was tipped before the first stone went in | the big T had left the small pad when the matching one came | items not set on the tape or on each other and taken out again | bowls that were empty when another went in |
| **C** | height a block fell | water spilled | how far a block was shoved that should not be | height an item fell | how far a doll or bowl leaned |
| **O** | straightness of the row, share of blocks the ruler pushed | distance of the water from the line in each mug | how exactly the right block covers each pad | value that arrives, against the best load's | bowls seated, dolls on mats, row in order |
| **P** | the surface that needs the least weight moved | the smallest stone that does it, or none | the block of the right size on the small pad | the load that is worth most on arrival | dolls on the mats they have in a complete row |
| **E** | weight moved between surfaces | pours | distance pushed | lifts | lifts |

Limits, reasons and the score of every execution we could think of are in `docs/pilots/<pilot>/design.md`, section
"Scoring".

## Try it

```bash
PY=~/anaconda3/envs/dojo6/bin/python
$PY -m kata selfcheck                                    # the parts of KATA against known answers
$PY -m task.RoboDojo.next_gen.pilots.run                 # every execution of the five pilots, on paper
$PY -m task.RoboDojo.next_gen.pilots.report push_T_two_targets       # score the recorded films again after a change
```

After a change in a spec, the last two show at once which scores and verdicts move. To score a run of your own in the
simulator, see `docs/agents.md`, `--agent none`.

## What it cannot do yet

- **It needs the simulator's true state.** Poses, contacts and the water level come from Isaac Sim, not from the cameras.
- **It measures what somebody thought of.** Executions nobody listed are scored by the same rules, but no one has checked
  that the result is fair. Five rounds of reviews were meant to find such cases, and each round found some.
- **The reward for every step has not been used for training.** It adds up to the score; whether a policy learns from it
  has not been tried.

The parts of KATA and all its ways to measure are described in `docs/next_gen/02_scope_framework.md`, which was written
for the draft before the simulator was used; where the two differ, the specs of the pilots count.
