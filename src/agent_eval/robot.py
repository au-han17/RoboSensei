"""What an agent can do with the robot: the tools, and how each is carried out.

A tool knows what a real robot would know: camera images, the calibration of the cameras, where its own hands are and
how far its fingers are open. No tool gives the pose, size or name of an object.

Lengths are centimetres and angles degrees, on a table with x to the robot's right, y away from it and z up. A hand is
described by the point between its fingertips and three angles, see ``HAND``.
"""

from __future__ import annotations

import math

import numpy as np

from src.agent_eval import watch
from task.RoboDojo.next_gen.pilots import arm
from task.RoboDojo.next_gen.pilots.moves import (
    JOINT_STEP,
    MORE,
    SIDES,
    STEP,
    STILL,
    TURN,
    Hands,
    _about,
    _between,
    _onward,
)

CAMERAS = {"head": "cam_head", "left_wrist": "cam_left_wrist", "right_wrist": "cam_right_wrist"}
SPEEDS = (2.0, 40.0)  # cm/s
SHORT = 1.0  # cm by which a hand may miss its target before the agent is told
HAND = {
    "x": "cm, to the robot's right",
    "y": "cm, away from the robot",
    "z": "cm above the table top",
    "tilt": "degrees between the hand and straight down: 0 points at the table, 90 points to the horizon",
    "yaw": "degrees about the vertical, counter-clockwise from above. At 0 the fingers close along x, and a tilted hand"
    " points away from the robot; at 90 they close along y, and a tilted hand points to the robot's left",
    "roll": "degrees about the direction in which the hand points",
}
OVER = "The episode is over. Nothing you do now has an effect."


class Refused(Exception):
    """A call that cannot be carried out; the text says why, and nothing has moved."""


def _numbers(**about) -> dict:
    return {name: {"type": "number", "description": text} for name, text in about.items()}


def _schema(required=(), **properties) -> dict:
    return {"type": "object", "properties": properties, "required": list(required), "additionalProperties": False}


_pictures = {
    "type": "array",
    "items": {"type": "string", "enum": list(CAMERAS)},
    "description": "cameras to return a picture from afterwards; the default is the head camera",
}
_hand = {"type": "object", "properties": _numbers(**HAND), "additionalProperties": False}
_side = {"type": "string", "enum": list(SIDES)}
TOOLS = [
    {
        "name": "look",
        "description": "Pictures (640 x 480) from the head camera and the camera on each wrist, and where the hands"
        " are. Takes no robot time.",
        "inputSchema": _schema(cameras={**_pictures, "description": "which cameras; the default is all three"}),
    },
    {
        "name": "move",
        "description": "Move the left hand, the right hand, or both at the same time, to a pose. What you leave out of"
        " a pose stays as it is. Fingertips go in a straight line and the hand turns evenly on the way; both hands"
        " start and arrive together. Nothing is avoided for you: a hand pushes what is in its way. If the pose or a"
        " part of the way is out of reach, nothing moves and you are told.",
        "inputSchema": _schema(
            left={**_hand, "description": "target of the left hand"},
            right={**_hand, "description": "target of the right hand"},
            speed={
                "type": "number",
                "description": "cm/s of the fingertips, 2 to 40, default 20; on a curved way, in its fastest part",
            },
            straight={
                "type": "boolean",
                "description": "false: all joints turn together; reaches more, but the way is curved and may dip",
            },
            pictures=_pictures,
        ),
    },
    {
        "name": "grip",
        "description": "Open or close the two fingers of a hand to a distance between them, 0 to 8.8 cm. 0 closes on"
        " whatever is in between and keeps squeezing. Returns how far apart the fingers ended up.",
        "inputSchema": _schema(
            ("hand", "width"), hand=_side, width={"type": "number", "description": "cm"}, pictures=_pictures
        ),
    },
    {
        "name": "wait",
        "description": "Keep both hands still for some seconds of robot time, at most 10. With every, you also see what"
        " the head camera saw meanwhile: one frame per that many seconds, numbered and with their times, six of them"
        " side by side in one picture. That is the way to follow something that moves by itself.",
        "inputSchema": _schema(
            ("seconds",),
            seconds={"type": "number"},
            every={
                "type": "number",
                "description": "seconds from frame to frame, 0.5 to 5; at most 12 frames in one call",
            },
            pictures=_pictures,
        ),
    },
    {
        "name": "go_home",
        "description": "Lift a hand, or one after the other, and bring it back to where it was at the start.",
        "inputSchema": _schema(
            hand={"type": "string", "enum": [*SIDES, "both"], "description": "the default is both"}, pictures=_pictures
        ),
    },
    {
        "name": "pixel_to_point",
        "description": "Where on a horizontal plane a pixel of a camera's present view lies: the point at height z (cm"
        " above the table, default 0) that this pixel shows. It is geometry from the camera's calibration, not a"
        " measurement: it is right only if what you see there is at that height. Takes no robot time.",
        "inputSchema": _schema(
            ("camera", "u", "v"),
            camera={"type": "string", "enum": list(CAMERAS)},
            **_numbers(u="pixels from the left edge", v="pixels from the upper edge", z="cm above the table"),
        ),
    },
    {
        "name": "done",
        "description": "End the episode, once the job is finished and both hands are home, or if you give up. It cannot"
        " be undone.",
        "inputSchema": _schema(
            ("report",), report={"type": "string", "description": "what you did, in a few sentences"}
        ),
    },
]

RESET = {
    "name": "reset_scene",
    "description": "Have the whole scene put back to where it was at the start, your arms too. Possible once in this"
    " episode. The robot time starts again, and only what you do afterwards counts.",
    "inputSchema": _schema(pictures=_pictures),
}


def tools(resets: int = 0) -> list[dict]:
    """The tools of a task whose instruction allows that many resets of the scene."""
    return [*TOOLS[:-1], RESET, TOOLS[-1]] if resets else TOOLS


def at_top_speed(side: str, start: np.ndarray, end: np.ndarray, parts: int = 40) -> float:
    """Metres that the fingertips would cover on a curved way if they were as fast all along as in its fastest part."""
    way = np.array([arm.place(side, start + i / parts * (end - start))[0] for i in range(parts + 1)])
    return parts * float(np.linalg.norm(np.diff(way, axis=0), axis=1).max())


def rotation(tilt: float, yaw: float, roll: float) -> np.ndarray:
    return arm.hand(90.0 - tilt, yaw, roll)


def angles(turned: np.ndarray) -> tuple[float, float, float]:
    """Tilt, yaw and roll of a hand; straight down they are not unique, and the roll is taken as 0."""
    pointing = turned[:, 0]
    tilt = math.degrees(math.acos(float(np.clip(-pointing[2], -1, 1))))
    if tilt < 1.0:
        return 0.0, math.degrees(math.atan2(-turned[1, 1], -turned[0, 1])), 0.0
    yaw = math.degrees(math.atan2(-pointing[0], pointing[1]))
    left = rotation(tilt, yaw, 0.0).T @ turned
    return tilt, yaw, math.degrees(math.atan2(left[2, 1], left[1, 1]))


class Robot:
    """Carries out the calls of an agent with :class:`Hands`.

    ``senses`` is the robot's own perception: ``pictures(names)``, ``camera(name)`` (intrinsics and pose in metres on
    the table), ``tip(side)``, ``opening(side)``, ``watching()`` (a context whose list fills with the frames of the head
    camera and their seconds) and ``clock()`` (seconds that the robot has moved or waited, and how many it may; None if
    thinking counts too, which ``episode.Clock`` keeps). ``resets`` is how often the scene may be reset.
    """

    def __init__(self, hands: Hands, senses, resets: int = 0):
        self.hands, self.senses = hands, senses
        self.tools, self.resets = tools(resets), resets

    def call(self, name: str, arguments: dict) -> tuple[str, dict]:
        """The answer in words, and pictures by camera. Raises ``Refused``, or ``Over`` of the world when time is up."""
        tool = next((tool for tool in self.tools if tool["name"] == name), None)
        if tool is None:
            raise Refused(f"There is no tool {name!r}.")
        known = tool["inputSchema"]["properties"]
        if unknown := set(arguments) - set(known):
            raise Refused(f"{name} does not know {sorted(unknown)}; it takes {list(known)}.")
        if missing := [key for key in tool["inputSchema"]["required"] if arguments.get(key) is None]:
            raise Refused(f"{name} needs {missing}.")
        return getattr(self, f"_{name}")(**{key: value for key, value in arguments.items() if value is not None})

    # Tools --------------------------------------------------------------------------------------------------

    def _look(self, cameras=tuple(CAMERAS)):
        return self.state(), self._see(cameras)

    def _move(self, left=None, right=None, speed=20.0, straight=True, pictures=("head",)):
        self._check(pictures)
        wanted = {side: pose for side, pose in (("left", left), ("right", right)) if pose}
        if not wanted:
            raise Refused("Give a pose for the left hand, the right hand, or both.")
        speed = _number("speed", speed)
        if not SPEEDS[0] <= speed <= SPEEDS[1]:
            raise Refused(f"The speed has to be between {SPEEDS[0]:g} and {SPEEDS[1]:g} cm/s.")
        goals = {side: self._goal(side, pose) for side, pose in wanted.items()}
        for joints in self._ways(goals, speed / 100) if straight else self._curve(self._ends(goals), speed / 100):
            self.hands._all_to(joints)
        self.hands.wait(0.2)
        notes = []
        for side, (target, _) in goals.items():
            off = 100 * float(np.linalg.norm(self.senses.tip(side) - target))
            if off > SHORT:
                notes.append(f"The {side} hand ended {off:.1f} cm from where you sent it: something held it up.")
        return self.state(notes), self._see(pictures)

    def _grip(self, hand, width, pictures=("head",)):
        self._check(pictures)
        width = _number("width", width) / 100
        if hand not in SIDES or not 0 <= width <= arm.OPENING + 1e-6:
            raise Refused(f"The hand is left or right and the width 0 to {100 * arm.OPENING:.1f} cm.")
        self.hands.grip(hand, width)
        for _ in range(MORE):
            before = self.senses.opening(hand)
            self.hands.wait(0.08)
            if abs(self.senses.opening(hand) - before) < STILL:
                break
        return self.state(), self._see(pictures)

    def _wait(self, seconds, every=None, pictures=None):
        self._check(pictures or ())
        seconds = _number("seconds", seconds)
        if not 0 < seconds <= 10:
            raise Refused("Wait more than 0 and at most 10 seconds.")
        if every is None:
            self.hands.wait(seconds)
            return self.state(), self._see(("head",) if pictures is None else pictures)
        every = _number("every", every)
        if not 0.5 <= every <= 5 or seconds / every > 12 + 1e-6:
            raise Refused("There can be a frame every 0.5 to 5 seconds, and at most 12 in one call.")
        with self.senses.watching() as seen:
            self.hands.wait(seconds)
        return self.state(), watch.pages(watch.pick(seen, every)) | self._see(pictures or ())

    def home(self) -> bool:
        """Whether both hands are where they were at the start."""
        return all(map(self.hands.at_home, SIDES))

    def _go_home(self, hand="both", pictures=("head",)):
        self._check(pictures)
        if hand not in (*SIDES, "both"):
            raise Refused("The hand is left, right or both.")
        for side in SIDES if hand == "both" else (hand,):
            if not self.hands.at_home(side):
                self.hands.up(side, 0.18)
                for joints in self._curve({side: arm.HOME}, SPEEDS[1] / 100):
                    self.hands._all_to(joints)
        self.hands.wait(0.2)
        return self.state(), self._see(pictures)

    def _reset_scene(self, pictures=("head",)):
        self._check(pictures)
        if not self.resets:
            raise Refused("The scene has been reset already, and there is no second time.")
        self.resets -= 1
        self.hands.reset_scene()
        note = "Everything is back where it was at the start. The robot time starts again."
        return self.state([note]), self._see(pictures)

    def _pixel_to_point(self, camera, u, v, z=0.0):
        self._check([camera])
        focal, pose = self.senses.camera(camera)
        ray = pose[:3, :3] @ np.array([(_number("u", u) - 320) / focal, (240 - _number("v", v)) / focal, -1.0])
        height = _number("z", z) / 100 - pose[2, 3]
        if abs(ray[2]) < 1e-6 or height / ray[2] <= 0:
            raise Refused(f"This pixel shows nothing at the height z = {z:g} cm.")
        x, y, _ = 100 * (pose[:3, 3] + height / ray[2] * ray)
        return f"x {x:.1f}, y {y:.1f} cm, if what you see there is {z:g} cm above the table.", {}

    # Movements ----------------------------------------------------------------------------------------------

    def _goal(self, side: str, pose: dict) -> tuple[np.ndarray, np.ndarray]:
        if not isinstance(pose, dict) or set(pose) - set(HAND):
            raise Refused(f"The pose of a hand is an object with some of {list(HAND)}.")
        place, facing = self.hands.tip(side)
        tilt, yaw, roll = angles(facing)
        now = dict(zip(HAND, [*(100 * place), tilt, yaw, roll], strict=True))
        now.update({name: _number(name, value) for name, value in pose.items() if value is not None})
        turned = facing if not {"tilt", "yaw", "roll"} & set(pose) else rotation(now["tilt"], now["yaw"], now["roll"])
        return np.array([now["x"], now["y"], now["z"]]) / 100, turned

    def _ways(self, goals: dict, speed: float) -> list[dict[str, np.ndarray]]:
        """Joints of the moving hands for every command of a straight movement, worked out before anything moves."""
        starts = {side: self.hands.tip(side) for side in goals}
        turns = {side: _between(starts[side][1], goals[side][1]) for side in goals}
        far = max(np.linalg.norm(goals[side][0] - starts[side][0]) for side in goals)
        most = max(angle for _, angle in turns.values())
        count = max(1, math.ceil(max(far / (speed * STEP), most / TURN)))
        joints, way = {side: self.hands.joints[side] for side in goals}, []
        for i in range(1, count + 1):
            for side, (target, _) in goals.items():
                place, facing = starts[side]
                axis, angle = turns[side]
                point = place + i / count * (target - place)
                found = _onward(side, point, _about(axis, i / count * angle) @ facing, joints[side])
                if found is None:
                    raise Refused(self._out_of_reach(side, point, goals[side]))
                joints = {**joints, side: found}
            way.append(joints)
        return way

    def _curve(self, ends: dict[str, np.ndarray], speed: float) -> list[dict[str, np.ndarray]]:
        """The same for a movement in which all joints turn together."""
        starts = {side: self.hands.joints[side].copy() for side in ends}
        turn = max(np.abs(end - starts[side]).max() for side, end in ends.items())
        far = max(at_top_speed(side, starts[side], end) for side, end in ends.items())
        count = max(1, math.ceil(max(far / (speed * STEP), turn / JOINT_STEP)))
        shares = [i / count for i in range(1, count + 1)]
        return [{side: starts[side] + share * (end - starts[side]) for side, end in ends.items()} for share in shares]

    def _ends(self, goals: dict) -> dict[str, np.ndarray]:
        ends = {}
        for side, (target, turned) in goals.items():
            ends[side] = arm.inverse(side, target, turned, self.hands.joints[side])
            if ends[side] is None:
                raise Refused(self._out_of_reach(side, target, goals[side]))
        return ends

    def _out_of_reach(self, side: str, point: np.ndarray, goal: tuple[np.ndarray, np.ndarray]) -> str:
        target, turned = goal
        x, y, z = 100 * point
        if arm.inverse(side, target, turned, self.hands.joints[side]) is not None:
            return (
                f"The {side} arm can take that pose but not go there in a straight line: it gets stuck near x {x:.1f},"
                f" y {y:.1f}, z {z:.1f}. Go by way of another point, or with straight = false."
            )
        tilt, yaw, roll = angles(turned)
        others = [(tilt, yaw + 180 - 360 * (yaw > 0))] if tilt < 1 else []  # closes along the same line
        others += [(other, yaw) for other in range(0, 91, 15)]
        for lean, heading in others:
            if arm.inverse(side, target, rotation(lean, heading, roll), self.hands.joints[side]) is not None:
                return f"The {side} arm cannot reach that pose. It could with tilt {lean:.0f} and yaw {heading:.0f}."
        return f"The {side} arm cannot reach that place, whatever the tilt at this yaw."

    # Senses -------------------------------------------------------------------------------------------------

    def state(self, notes=()) -> str:
        gone, limit = self.senses.clock()
        lines = [*notes, *self.senses.remarks()]
        for side in SIDES:
            tilt, yaw, roll = angles(self.hands.tip(side)[1])
            x, y, z = 100 * self.senses.tip(side)
            width = 100 * arm.OPENING * self.senses.opening(side)
            lines.append(
                f"{side} hand: x {x:.1f}, y {y:.1f}, z {z:.1f} cm; tilt {tilt:.0f}, yaw {yaw:.0f}, roll {roll:.0f};"
                f" fingers {width:.1f} cm apart"
            )
        if limit is not None:
            lines.append(f"robot time: {gone:.1f} of {limit:.0f} s used")
        return "\n".join(lines)

    def _check(self, cameras) -> None:
        if not isinstance(cameras, (list, tuple)) or set(cameras) - set(CAMERAS):
            raise Refused(f"The cameras are {list(CAMERAS)}; {cameras!r} is not a list of these.")

    def _see(self, cameras) -> dict:
        self._check(cameras)
        return self.senses.pictures(list(dict.fromkeys(cameras))) if cameras else {}


def _number(name: str, value) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise Refused(f"{name} has to be a number, not {value!r}.")
    return float(value)
