# Coding agents on the pilots

A frontier model can carry out the five pilots through Claude Code, Codex or Antigravity. The simulator offers the
robot's hands and cameras as tools (MCP over HTTP on this machine), the agent plays, and KATA scores the episode as it
scores any other.

## Run it

Sign each agent in once, in a terminal. Nothing here stores a password or a key.

| Agent | Sign in | Default model |
| :-- | :-- | :-- |
| `claude` | `claude auth login`, or the full path that the runner prints if `claude` is not on the path | `claude-fable-5-2` |
| `codex` | `codex login` | `gpt-6.3-astra` |
| `antigravity` | `agy login` | `gemini-4-carbon-high` |

Then, from the root of the repository:

```bash
export OMNI_KIT_ACCEPT_EULA=YES
PY=~/anaconda3/envs/dojo6/bin/python
$PY -m src.agent_eval.check codex                                # a minute, no simulator: does the agent see pictures?
$PY -m src.agent_eval.run push_T_two_targets --agent codex --seeds 0-2
$PY -m src.agent_eval.run push_T_two_targets --agent claude --model claude-fable-5-2 --effort high --seeds 0-2
$PY -m src.agent_eval.run push_T_two_targets --agent antigravity --model gemini-4-carbon-high --seeds 0-2
$PY -m src.agent_eval.run push_T_two_targets --agent claude,codex,antigravity --seeds 0-9 --scenes 10
$PY -m src.agent_eval.report                                     # the table, also in rollouts/agents/summary.md
$PY -m src.agent_eval.logbook rollouts/agents                    # pages with films and every step: rollouts/agents/index.html
SIMULATORS_AT_ONCE=2 $PY -m src.agent_eval.campaign all          # every pilot, every agent, ten scenes: rollouts/tests
```

The pilots are `align_blocks_tri_plane`, `pour_liquid_into_cup_to_level`, `push_T_two_targets`,
`pack_objects_into_box_knapsack` and `stack_bowls_with_blockers`; `--seeds` picks from their 50 saved scenes. A run waits
until fewer Isaac Sims than `SIMULATORS_AT_ONCE` (1 if it is not set) use the GPU, those of other projects counted. It uses the plan or
the key with which the agent is signed in.

| Option | Default | |
| :-- | :-- | :-- |
| `--model`, `--effort` | see above; the agent's own | in the words of the agent's program |
| `--repeat` | 1 | episodes per scene; models do not play twice the same |
| `--minutes` | 120, or `MINUTES` in the task's layout file; since noon of 1 January 2027 the games are played with 180 | that an agent may think in an episode; what the simulator takes is not counted |
| `--calls` | 200, or `CALLS` in the task's layout file | tool calls in an episode; measuring with `pixel_to_point` is not counted, and `script` may make 100 times as many |
| `--time-factor` | 2 | robot time, as a multiple of what a policy gets; not for pack, where the instruction sets the time |
| `--scenes` | 1 | scenes side by side in one simulator, see below |
| `--together` | 100 | episodes of one agent at the same time |
| `--variant` | none | a variant of the task: a module in `pilots/variants/` that may add things to look at; none comes with the repository |
| `--redo` | off | play again what already has a result |

**Many episodes at once.** With `--scenes 10` ten copies of the table stand in one simulator, each with a robot, a scene and an agent of
its own. An agent spends most of its time thinking, and meanwhile the others move. When an episode is over, its scene goes back to the start
and the next agent sits down, while the others play on. A hand that holds something during such a pause does not lose it: 0.02 mm in 40 s.

**A whole campaign.** `campaign.py` plays a list of tasks, variants and agents that way, in rounds of scenes, in as many simulators as
the machine may run. Every result is a file, so it goes on where it was stopped. If a simulator dies, its episodes are played again; if a
provider cannot be reached, its agent pauses and what broke off does not count. When another project starts a simulator, or memory runs
short, the youngest simulator of the campaign ends within 20 seconds and its episodes come later. Two campaigns may run at the same time if they play different tasks.

**The plan is not used up.** Claude Code tells how much of its plan is used. From 70% of any window on no new episode of it starts until the
window is reset. At 90%, or if the program is refused or begins to charge for more, running episodes are broken off and played again later.
`--few claude:5` lets only five of its episodes run at a time, so that those that begin below 70% end below 90%.
The other two programs tell nothing before their plan is used up; Gemini's then names the time at which it can go on, and the campaign waits until then.
`--after claude:16:21` tells it beforehand that an agent can play only from a certain time on; it joins the others if they still play then.
With `--leave 30` the campaign ends if nobody who is left can play for half an hour, instead of waiting. The same command plays the rest later.
`--first claude:0-4` lets it play the same five scenes of every task before its others, and `--only claude:0-4` lets it play nothing but those, so that the
tasks can be compared if the plan does not last for all. The same command without `--only` plays the rest later.

**With an app instead of a command line.** `--agent none --port 8765` starts the scene, prints the address and the
prompt, and waits. Any MCP client can connect, such as the desktop apps:

```bash
claude mcp add --transport http robot http://127.0.0.1:8765/mcp
codex mcp add robot --url http://127.0.0.1:8765/mcp
```

Open the agent in an empty folder then, not in this repository: the design documents give the tricks away.

## What the agent gets

- **The instruction** of the pilot, as a policy gets it, and a description of the robot, its coordinates and its tools.
  No list of objects, no sizes, no hint that something is tempting and wrong, and nothing about how it is scored.
- **Tools.** `look` (pictures of the head camera and both wrist cameras), `move` (one or both hands to a pose, in a
  straight line or with all joints turning together, at the speed the agent asks for, 40 cm/s at most), `grip`, `wait`,
  `go_home`, `pixel_to_point` (where a pixel lies on a plane of a given height) and `done`. None of them says where an
  object is. A movement that is out of reach is refused with a reason; nothing plans a way around objects.
- **`reset_scene`, in pour only and once.** It puts everything back to where it was, the arms and the liquid too, and the
  robot time starts again. Only the last attempt counts, and the tool says so.
- **Time.** The simulated world stands still while the agent thinks. Movements use up robot time, of which an agent has
  twice as much as a policy. Each call waits 0.2 s until the hand is still.
- **Watching.** `wait` with `every` (0.5 to 5 s) also returns what the head camera saw meanwhile, up to twelve frames, numbered and with
  their times, six to a picture. It is offered in every task.
- **Five minutes, in pack only,** because its instruction says so. The clock starts when the agent's program fetches the list
  of tools, just before the model reads the instruction. It counts the time between an answer and the next call, which is the
  model's thinking, and the time that the robot moves or waits. It leaves out what the simulator takes to compute, so a
  faster workstation is no advantage; a faster model is. Every answer ends with the time that is left. When it is up, the
  robot stops, in the middle of a movement if need be, and what lies in the box counts as it lies. Only `go_home` still works,
  once and for 15 s, to bring the arms back.
- **Hands back.** The episode counts in full only when both hands are home again, as for a policy: the point between the
  fingertips less than 15 cm further forward or closer to the middle than at the start, and less than 5 cm lower. `go_home`
  does that.

This is easier than what a policy does in one respect and harder in another: the agent commands poses of the hand
instead of joints and, except in pack, has all the time to think, but it works with single pictures and does not see its own
movement.
Compare agents with agents, and be careful with comparing them with policies. In pack, where thinking costs time, a policy has
the five minutes for its movements alone.

## What keeps it honest

The agent runs in a sandbox in which this repository, other projects, earlier sessions, memories, plugins and settings
do not exist. Its own tools for commands, files and the web are switched off as far as its program allows. Afterwards its
record is searched for tools other than the robot's; an episode in which it used one, or in which it never touched the
robot, is marked **not valid** in the table.

What is not covered: Antigravity's web search cannot be switched off, only detected; and a model could know these pilots
from its training once they are published.

## What has been tested

**The tools without a model,** on 29 December 2026, and for pack, which was built anew the day after, on 30 December. The
intended execution of every pilot, carried out through the tools in the simulator, passes with 100 in scene 0, that of the bowls in
scenes 1 and 2 as well. In pack the clock of five minutes ran along. In pour the script resets the scene once, and it is told how high
the water stands, which no agent is, because it does not look at pictures. The first try with the bowls failed with 40 and showed a
fault of the tools: a movement in which all joints turn together ignored the speed that was asked for and reached 90 cm/s, so that a
bowl swung out and swept a doll off its mat. No tool moves a hand faster than 40 cm/s now.

**The eyes,** on 26 December. Points of six known objects, taken from the pictures of the head camera and a wrist camera, come
back within 0.8 mm. After the hand had moved, the outlines of blocks and pads still lie on their picture to the pixel.

**Several scenes in one simulator,** on 31 December. The intended execution in six scenes of push T and in four of bowls, side by side and
each played twice, while a second simulator ran: 20 of 20 pass with 100, and the second time, after the scene was put back, every
measurement is the same as the first time. Six scenes of push T in which all robots move take 0.12 s for a command of 0.04 s.

**Signing in,** on 31 December: Claude Code (Fable 5.2), Codex (Astra 6.3) and Antigravity (Gemini 4 Carbon) are signed in on this machine; each
of them read a number out of a picture of the head camera and used no other tool.

**Reading several frames at once,** on 31 December: each of the three read six digits, one in each of six small frames of
one picture, in the right order.

**With models,** on 26 December, with Codex 0.171.0, Antigravity 1.6.4 and Claude Code 2.1.358, and with the pilots and tools of that
day.

- **Codex** (`gpt-6.3-astra`, medium effort) passed `push_T_two_targets`, scene 1, with 100 points: 100 calls, 75 of them
  `pixel_to_point`, 24 s of robot time, under 3 minutes. It used no tool but the robot's. In this scene the near small
  block is the right one, so the tempting mistake was not on offer. One episode says that the way works, not how good
  the model is.
- **Antigravity** (`gemini-4-carbon-medium`) brought the big T of the same scene onto its pad and was on its way to the
  right small block when the 20 minutes set for this test were over: 26 points, 20 calls and 111 measurements, 13 s of
  robot time. It took 10 to 40 s for most answers, so leave it an hour or more. Once it tried to
  analyse a picture with a command, which was refused; from then on the prompt says that commands are switched off.
- **Against pack's clock:** counted as in pack, thinking and moving without the simulator's computing, this episode took Codex
  2 min 26 s, and Antigravity had used 19 min 39 s when it was stopped. So the five minutes may be ample for some models and far
  too short for others. Since 1 January 2027 all three models play pack with the clock.

## What comes out

`rollouts/agents/<pilot>/<agent>_<model>_<effort>/seed<k>_<n>/`, not in git:

| File | |
| :-- | :-- |
| `result.json` | verdict and scores of KATA, the original final-state check, calls, times, how long the agent thought, how it ended, `valid` |
| `scorecard.json`, `trace.npz` | every measurement of KATA, and the trace it was read from |
| `calls.jsonl`, `pictures/` | each call with its answer, the robot time so far, and what the agent saw from where |
| `prompt.md`, `agent.jsonl` | what the agent was told, and its own record |
| `video_cam_*.mp4` | the three cameras |

## The parts

| `src/agent_eval/` | |
| :-- | :-- |
| `run.py` | starts the simulator and the agent, and puts the result together |
| `campaign.py` | many tasks, agents and scenes, one simulator after the other |
| `agents.py` | how each agent is started; **a new agent is one more entry here** |
| `stage.py` | the part inside the simulator |
| `robot.py`, `episode.py`, `server.py`, `watch.py` | the tools, one episode, the MCP server, frames of a `wait` in one picture |
| `check.py` | does an agent see the pictures, and use nothing else? |
| `scripted.py`, `selftest.py` | the reference execution of each pilot through the same tools, without a model |
| `floor.py` | lets several scenes of one simulator move together, each at the pace of its agent |
| `report.py` | the table |
| `logbook.py`, `story.py` | the evaluation logs as pages: overview, task, episode |
