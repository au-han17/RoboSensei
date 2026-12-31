"""Water that is made of particles only while it flows. What stands in a mug is one body with a counted level.

A stone that sinks into a mug full of particles rides on those that cannot get past it, and particles that are squeezed
take up less room than water. So a particle that reaches the surface in a mug is taken up into the water there: the level
follows from the amount, and from the stones as far as they are under it. When there is more than the mug holds, because
stones go in or because the mug is tilted, the rest leaves over the lowest point of the rim, as particles again. A particle
that comes to rest anywhere else is spilled for good and becomes a drop. While the bottle is upright and nothing is in the
air, all particles are put aside far below the floor, each by itself: those in the bottle go where it goes, and a step of the
simulator costs hardly more than in a scene without water. (Their system is never switched off. When several scenes did that
side by side, the water of another one sometimes stood still or ran like honey for seconds after it was switched on again.)

:class:`Standing` keeps count, :class:`Drawing` is what the cameras see of it. Lengths are metres in the frame of the
pilots, amounts are cubic metres.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np
from pxr import Gf, Sdf, UsdGeom, UsdShade, Vt

# Where a particle is, if it is not part of the water in a mug (0, 1, ...): it moves by itself, in a tilted bottle or in the
# air; it goes along with the upright bottle; it lies on the table, or below it, for good.
FREE, KEPT, LANDED = -1, -2, -3
# Tilt of the bottle at which its water begins to move, and below which it may rest (degrees).
WAKES, SLEEPS = 35.0, 25.0
CALM = 0.5  # seconds without anything in the air before the particles are put aside
STAYS = 0.3  # seconds after which a particle in a mug belongs to its water wherever it is
# A particle that has been slower than so many m/s, or lower than so many metres over the table, for so many seconds has
# landed: on a table water spreads and stops, which particles do not.
STILL, SLOW, LOW = 0.4, 0.04, 0.012
# With the bottle upright, a share of the water as small as this has landed after so many seconds anyway.
FEW, LATE = 0.005, 2.0
BELOW = -0.03  # height at which a particle has fallen off the table
CELLS = 24  # columns across a mug, to work out what a tilted one holds
SIDES = 72  # of the drawn water
BLUE = (0.25, 0.55, 0.85)


@dataclass
class Mug:
    """A round cavity. In the frame of the object its axis is z through ``at``, and ``at[2]`` the height of its floor."""

    radius: float
    depth: float
    at: tuple = (0.0, 0.0, 0.0)
    wall: float = 0.003
    amount: int = 0  # particles that have been taken up
    level: float = 0.0  # of the surface over the floor, along the axis
    owed: float = 0.0  # volume that is on its way over the rim
    slope: tuple = (0.0, 0.0)  # of the surface in the frame of a tilted mug
    known: tuple = field(default=(), repr=False)  # what the level was worked out for

    @property
    def area(self) -> float:
        return np.pi * self.radius**2


@dataclass(frozen=True)
class Bottle:
    """The outline of a bottle: radius at each height over its underside, up to the mouth. What is within it is in the bottle."""

    heights: tuple
    radii: tuple

    def holds(self, points: np.ndarray) -> np.ndarray:
        wide = np.interp(points[:, 2], self.heights, self.radii)
        inside = np.hypot(points[:, 0], points[:, 1]) < wide
        return inside & (points[:, 2] > self.heights[0]) & (points[:, 2] < self.heights[-1])


@lru_cache(maxsize=8)
def columns(radius: float) -> np.ndarray:
    """Middles of equal squares that cover a round floor."""
    steps = ((np.arange(CELLS) + 0.5) / CELLS * 2 - 1) * radius
    points = np.stack(np.meshgrid(steps, steps), axis=-1).reshape(-1, 2)
    return points[np.hypot(*points.T) < radius]


def under(level: float, slope, solids) -> float:
    """Volume of solids below the surface ``level + slope . (x, y)``. Each is given as sample points, the volume and the
    height that a point stands for."""
    total = 0.0
    for points, each, thick in solids:
        covered = (level + points[:, :2] @ slope - points[:, 2]) / thick + 0.5
        total += each * float(np.clip(covered, 0.0, 1.0).sum())
    return total


def height_of(volume: float, mug: Mug, slope, solids) -> float:
    """Height of the surface over the middle of the floor."""
    if volume <= 0:
        return 0.0
    leans = bool(np.abs(slope).max() > 1e-3)
    spots = columns(mug.radius)
    rise, each = spots @ np.asarray(slope), mug.area / len(spots)
    low, high = -1.0 if leans else 0.0, mug.depth * 3 + float(np.abs(rise).max())
    for _ in range(32):
        middle = (low + high) / 2
        room = each * float(np.maximum(middle + rise, 0.0).sum()) if leans else mug.area * max(middle, 0.0)
        low, high = (middle, high) if room - under(middle, slope, solids) < volume else (low, middle)
    return (low + high) / 2


def tilt_of(rotation) -> float:
    return float(np.degrees(np.arccos(np.clip(rotation[2, 2], -1.0, 1.0))))


def slope_of(rotation) -> np.ndarray:
    """How the level surface of the world leans in the frame of a tilted mug."""
    up = np.asarray(rotation)[2]
    return -up[:2] / max(up[2], 0.05)


class Standing:
    """The water of one scene. Every pose is (position, rotation) of an object's underside in the frame of the pilots."""

    def __init__(self, fluid, origin, mugs: dict[str, Mug], bottle: Bottle, amount: float, size: float, at):
        """``fluid`` holds the particles, ``origin`` is that of the pilots' frame in the world, ``amount`` the volume of all
        the water, however many particles there are, ``size`` their radius, and ``at`` the pose of the bottle: it stands."""
        self.fluid, self.mugs, self.bottle, self.size = fluid, mugs, bottle, size
        UsdGeom.Imageable(fluid.point_instancer).MakeInvisible()  # what is seen of it is drawn, see below
        frame = np.asarray(fluid.point_instancer.ComputeLocalToWorldTransform(0), dtype=float)
        frame[3, :3] -= np.asarray(origin, dtype=float)
        self.frame, self.back = frame, np.linalg.inv(frame)
        self.found = self._read()
        self.points = self.found.copy()
        count = len(self.points)
        self.per = amount / count
        side = int(np.ceil(np.sqrt(count)))
        spots = np.stack(np.divmod(np.arange(count), side), axis=1) - side / 2
        # Those that were taken up fall far below the floor, each by itself, until they are put back up there.
        self.parked = np.column_stack([spots * max(3 * size, 0.004), np.full(count, -2.0)])
        self.awake, self.held = True, False
        self.turn = 0
        local = (self.points - at[0]) @ at[1]
        self.strays = int((~bottle.holds(local)).sum())  # none, or the bottle was filled too high
        local[~bottle.holds(local)] = (0.0, 0.0, np.median(local[:, 2]))
        self.first = local
        self.start_again()

    # States ---------------------------------------------------------------------------------------------------

    def start_again(self) -> None:
        """All of it back in the bottle, wherever that stands, and at rest."""
        count = len(self.points)
        self.where, self.kept = np.full(count, KEPT), self.first.copy()
        self.since, self.still = np.zeros(count), np.zeros(count)  # seconds in a mug, seconds without moving
        self.speeds, self.drops = np.zeros((count, 3)), np.zeros((0, 3))
        self.inside, self.out, self.falling = count, np.zeros(0, dtype=int), np.zeros(count, dtype=bool)
        for mug in self.mugs.values():
            mug.amount, mug.level, mug.owed, mug.known = 0, 0.0, 0.0, ()
        self._sleep()

    def leave(self) -> None:
        """As it was found, should the next scene use the same particles; usually they are gone with the scene."""
        if self.fluid.point_instancer.GetPrim().IsValid():
            self._write(self.found, np.zeros_like(self.found))

    def _put_aside(self) -> None:
        self._write(self.parked, np.zeros_like(self.parked))

    def _sleep(self) -> None:
        self._put_aside()
        self.awake, self.held, self.calm = False, False, 0.0

    def _wake(self, bottle) -> None:
        position, rotation = bottle
        kept = self.where == KEPT
        self.points[kept] = self.kept[kept] @ rotation.T + position
        self.where[kept] = FREE
        self.points[self.where != FREE] = self.parked[self.where != FREE]
        self.speeds[:] = self.since[:] = self.still[:] = 0.0
        self.awake, self.calm = True, 0.0
        self._write(self.points, self.speeds)

    def hold(self) -> None:
        """The world goes on without this scene: what flows stands still in the air."""
        if self.awake and not self.held:
            self.points, self.held = self._read(), True
            self._put_aside()

    def go_on(self) -> None:
        if self.held:
            self.held = False
            self._write(self.points, self.speeds)

    def _read(self) -> np.ndarray:
        points = np.asarray(self.fluid.point_instancer.GetPositionsAttr().Get(), dtype=float)
        return points @ self.frame[:3, :3] + self.frame[3, :3]

    def _write(self, points, speeds=None) -> None:
        points = points @ self.back[:3, :3] + self.back[3, :3]
        self.fluid.point_instancer.GetPositionsAttr().Set(Vt.Vec3fArray.FromNumpy(points.astype(np.float32)))
        if speeds is not None:
            speeds = (speeds @ self.back[:3, :3]).astype(np.float32)
            self.fluid.point_instancer.GetVelocitiesAttr().Set(Vt.Vec3fArray.FromNumpy(speeds))

    # Counts ---------------------------------------------------------------------------------------------------

    @property
    def in_bottle(self) -> int:
        return self.inside if self.awake else int((self.where == KEPT).sum())

    @property
    def spilled(self) -> int:
        """Particles on the table or below it, those that are about to come to rest there included."""
        return int((self.where == LANDED).sum()) + int(self.falling.sum())

    @property
    def flying(self) -> np.ndarray:
        """Which particles have left a vessel and not come to rest yet."""
        return self.out[self.where[self.out] == FREE]

    def where_it_is(self) -> dict[str, int]:
        found = {name: mug.amount for name, mug in self.mugs.items()}
        found |= {"bottle": self.in_bottle, "spilled": self.spilled}
        return found | {"in_the_air": len(self.points) - sum(found.values())}

    # Flow -----------------------------------------------------------------------------------------------------

    def step(self, seconds: float, bottle, poses: dict, solids: dict) -> None:
        """What has happened since the last call. ``solids`` names for each mug what lies in it: (sample points in the
        frame of its cavity, volume and height that a point stands for, height of its top)."""
        if not self.awake:
            if tilt_of(bottle[1]) >= WAKES or self._runs_over(poses, solids):
                self._wake(bottle)
            return
        before, self.points = self.points, self._read()
        self.speeds = (self.points - before) / seconds
        free = np.flatnonzero(self.where == FREE)
        held = self.bottle.holds((self.points[free] - bottle[0]) @ bottle[1])
        self.inside = int(held.sum())
        self.out = out = free[~held]
        near, changed = np.zeros(len(self.points), dtype=bool), False
        for number, (name, mug) in enumerate(self.mugs.items()):
            position, rotation = poses[name]
            mug.slope, own = slope_of(rotation), solids.get(name, [])
            local = (self.points[out] - position) @ rotation - mug.at
            inside = (np.hypot(local[:, 0], local[:, 1]) < mug.radius) & (local[:, 2] < mug.depth)
            inside &= local[:, 2] > -2 * self.size
            near[out[inside]] = True
            top = max([mug.level, *(top for *_, top in own)])
            arrived = inside & (local[:, 2] < top + local[:, :2] @ mug.slope + 1.5 * self.size)
            arrived |= inside & (self.since[out] > STAYS)
            if arrived.any():
                self.where[out[arrived]] = number
                mug.amount += int(arrived.sum())
                changed = True
            changed |= self._settle(number, mug, position, rotation, [part[:3] for part in own], seconds)
        self.since = np.where(near, self.since + seconds, 0.0)
        changed |= self._land(out[(self.where[out] == FREE) & ~near[out]], seconds, bottle)
        if changed:
            away = self.where != FREE
            self.points[away] = self.parked[away]
            self._write(self.points)

    def _land(self, out: np.ndarray, seconds: float, bottle) -> bool:
        """What lies still outside of the vessels, or has fallen off the table, is spilled."""
        rests = np.zeros(len(self.points), dtype=bool)
        rests[out] = (np.linalg.norm(self.speeds[out], axis=1) < SLOW) | (self.points[out, 2] < LOW)
        self.still = np.where(rests, self.still + seconds, 0.0)
        self.falling = np.zeros(len(self.points), dtype=bool)
        self.falling[out] = self.points[out, 2] < 0.015
        landed = out[(self.still[out] > STILL) | (self.points[out, 2] < BELOW)]
        upright = tilt_of(bottle[1]) < SLEEPS
        flying = len(out) - len(landed)
        self.calm = self.calm + seconds if upright and flying <= FEW * len(self.points) else 0.0
        if self.calm >= LATE:
            landed, flying = out, 0
        if len(landed):
            self.where[landed], self.falling[landed] = LANDED, False
            there = self.points[landed]
            self.drops = np.vstack([self.drops, there[np.abs(there[:, 2] - self.size) < 0.012]])
        if upright and not flying and self.calm >= CALM:
            loose = self.where == FREE
            self.kept[loose] = (self.points[loose] - bottle[0]) @ bottle[1]
            self.where[loose], self.falling[:] = KEPT, False
            self._sleep()
            return False  # nothing moves any more, so nothing has to be told where to go
        return bool(len(landed))

    def _runs_over(self, poses, solids) -> bool:
        """While the particles rest: new levels, because stones move; true if water has to leave a mug."""
        over = False
        for name, mug in self.mugs.items():
            _, rotation = poses[name]
            mug.slope, own = slope_of(rotation), [part[:3] for part in solids.get(name, [])]
            self._level(mug, own)
            over |= mug.amount > 0 and self._surplus(mug, own, float(rotation[2, 2])) > self.per
        return over

    def _level(self, mug: Mug, solids) -> None:
        known = (mug.amount, *np.round(mug.slope, 3), *(round(float(points.sum()), 3) for points, *_ in solids))
        if known != mug.known:
            mug.known, mug.level = known, height_of(mug.amount * self.per, mug, mug.slope, solids)

    def _surplus(self, mug: Mug, solids, upright: float) -> float:
        """Volume in a mug beyond what it holds at this angle."""
        steep = float(np.hypot(*mug.slope))
        if mug.level + mug.radius * steep <= mug.depth and upright > 0.05:
            return 0.0
        full, spots = mug.depth - mug.radius * steep, columns(mug.radius)
        room = mug.area / len(spots) * float(np.maximum(full + spots @ mug.slope, 0.0).sum())
        return mug.amount * self.per - (room - under(full, mug.slope, solids) if upright > 0.05 else 0.0)

    def _settle(self, number: int, mug: Mug, position, rotation, solids, seconds: float) -> bool:
        """The level for the amount in the mug, and what runs over the rim."""
        self._level(mug, solids)
        over = self._surplus(mug, solids, float(rotation[2, 2])) if mug.amount else 0.0
        if over <= 0:
            return False
        mug.owed += min(over, max(60e-6, 6 * over) * seconds)  # 60 ml/s, faster when a lot has to go
        leaving = min(int(mug.owed / self.per), mug.amount)
        if leaving <= 0:
            return False
        mug.owed -= leaving * self.per
        gone = np.flatnonzero(self.where == number)[:leaving]
        self.where[gone], self.since[gone], self.still[gone] = FREE, 0.0, 0.0
        mug.amount -= leaving
        mug.known = ()
        self.points[gone] = self._over_the_rim(mug, position, rotation, leaving)
        return True

    def _over_the_rim(self, mug: Mug, position, rotation, number: int) -> np.ndarray:
        """Places just outside the lowest point of the rim, or all around it when the mug stands upright."""
        out, wide = mug.radius + mug.wall + 1.2 * self.size, 2.4 * self.size
        if np.hypot(*mug.slope) > 0.03:
            middle, spread = np.arctan2(mug.slope[1], mug.slope[0]), wide / out
            angles = middle + spread * (np.arange(number) - (number - 1) / 2)
        else:
            self.turn += 1
            angles = 2.399963 * (self.turn * 7 + np.arange(number))  # the golden angle: never twice at one place
        rim = np.stack([out * np.cos(angles), out * np.sin(angles), np.full(number, mug.depth + 0.2 * self.size)], 1)
        return (rim + mug.at) @ np.asarray(rotation).T + position


# What the cameras see -----------------------------------------------------------------------------------------


class Drawing:
    """The water of one scene to the eye, in one opaque blue: a body in each mug, a drop for every particle that has left the
    bottle, drawn out along its way, and a flat one for each that lies on the table. Water that can be seen through is not
    drawn at all behind the glass of a mug."""

    DROP, FLAT = (
        0.0028,
        (0.0050, 0.0050, 0.0012),
    )  # half as wide as a drop in the air, and half the axes of one that lies
    SMEAR = 0.004  # seconds of its way that a flying drop is longer
    INSIDE = 0.0016  # by which the drawn water is narrower than the mug: so the line in the glass stands clear of both

    def __init__(self, stage, path: str, origin, mugs: dict[str, str], at):
        """``mugs`` names the prim of each mug: its water is drawn as a child of it, and goes where it goes. ``at`` is the
        middle of the floor of the cavity in the frame of that prim."""
        self.look, self.last, self.at = self._blue(stage, f"{path}/look"), {}, np.asarray(at, dtype=float)
        self.bodies = {name: self._body(stage, f"{prim}/water") for name, prim in mugs.items()}
        self.drops = UsdGeom.PointInstancer.Define(stage, f"{path}/drops")
        UsdGeom.XformCommonAPI(self.drops).SetTranslate(Gf.Vec3d(*map(float, origin)))
        ball = UsdGeom.Sphere.Define(stage, f"{path}/drops/ball")
        ball.CreateRadiusAttr(1.0)
        self._paint(ball)
        self.drops.CreatePrototypesRel().SetTargets([ball.GetPath()])

    @staticmethod
    def _blue(stage, path: str):
        material = UsdShade.Material.Define(stage, path)
        shader = UsdShade.Shader.Define(stage, f"{path}/shader")
        shader.CreateIdAttr("UsdPreviewSurface")
        shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*BLUE))
        shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.15)
        material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
        return material

    def _paint(self, shape) -> None:
        UsdShade.MaterialBindingAPI.Apply(shape.GetPrim()).Bind(self.look)

    def _body(self, stage, path: str):
        body = UsdGeom.Mesh.Define(stage, path)
        counts, corners = [], []
        for k in range(SIDES):
            m = (k + 1) % SIDES
            corners += [k, m, SIDES + m, SIDES + k, 2 * SIDES, m, k, 2 * SIDES + 1, SIDES + k, SIDES + m]
            counts += [4, 3, 3]
        body.CreateFaceVertexCountsAttr(Vt.IntArray(counts))
        body.CreateFaceVertexIndicesAttr(Vt.IntArray(corners))
        body.CreateSubdivisionSchemeAttr("none")
        self._paint(body)
        return body

    def clear(self) -> None:
        """Nothing is there any more, should the next scene use the same mugs; usually they are gone with the scene."""
        if not self.drops.GetPrim().IsValid():
            return
        for body in self.bodies.values():
            body.GetPointsAttr().Set(Vt.Vec3fArray.FromNumpy(self._corners(Mug(0.01, 0.01)).astype(np.float32)))
        self.drops.CreateProtoIndicesAttr().Set(Vt.IntArray(0))
        self.drops.CreatePositionsAttr().Set(Vt.Vec3fArray(0))
        self.last = {}

    def show(self, water: Standing) -> None:
        for name, mug in water.mugs.items():
            key = (mug.amount > 0, round(1e4 * mug.level), *np.round(100 * np.asarray(mug.slope)))
            if key != self.last.get(name):
                self.last[name] = key
                points = self._corners(mug) + self.at
                self.bodies[name].GetPointsAttr().Set(Vt.Vec3fArray.FromNumpy(points.astype(np.float32)))
                reach = np.array([points.min(axis=0), points.max(axis=0)], dtype=np.float32)
                self.bodies[name].GetExtentAttr().Set(Vt.Vec3fArray.FromNumpy(reach))
        self._scatter(water)

    @staticmethod
    def _corners(mug: Mug) -> np.ndarray:
        """A ring on the floor, a ring at the surface, and their middles, over the middle of the floor."""
        radius, angles = mug.radius - Drawing.INSIDE, 2 * np.pi * np.arange(SIDES) / SIDES
        ring = np.stack([radius * np.cos(angles), radius * np.sin(angles)], axis=1)
        tops = np.clip(max(mug.level, 0.0) + ring @ np.asarray(mug.slope), 0.0002, mug.depth)
        if mug.amount == 0:
            ring, tops = ring * 0.01, np.full(SIDES, 0.0002)
        low, high = np.column_stack([ring, np.full(SIDES, 0.0001)]), np.column_stack([ring, tops])
        middle = float(np.clip(mug.level, 0.0002, mug.depth)) if mug.amount else 0.0002
        return np.vstack([low, high, [[0, 0, 0.0001], [0, 0, middle]]])

    def _scatter(self, water: Standing) -> None:
        flying = water.flying
        key = (len(water.drops), len(flying), float(water.points[flying].sum()) if len(flying) else 0.0)
        if key == self.last.get("drops"):
            return
        self.last["drops"] = key
        speeds = water.speeds[flying]
        fast = np.linalg.norm(speeds, axis=1, keepdims=True)
        way = np.where(fast > 0.05, speeds / np.maximum(fast, 1e-9), (0.0, 0.0, 1.0))
        long = np.column_stack([np.full((len(flying), 2), self.DROP), self.DROP + self.SMEAR * fast[:, 0]])
        points = np.vstack([water.points[flying], water.drops * (1, 1, 0) + (0, 0, self.FLAT[2] / 2)])
        sizes = np.vstack([long, np.tile(self.FLAT, (len(water.drops), 1))])
        turns = np.zeros((len(points), 4), dtype=np.float32)  # x, y, z, w: from upright to the way it flies
        turns[:, 3] = 1.0
        w = 1.0 + way[:, 2]
        turns[: len(way)] = np.column_stack([-way[:, 1], way[:, 0], np.zeros(len(way)), w])
        turns[: len(way)][w < 1e-3] = (1.0, 0.0, 0.0, 0.0)
        turns /= np.linalg.norm(turns, axis=1, keepdims=True)
        self.drops.CreateProtoIndicesAttr().Set(Vt.IntArray(len(points), 0))
        self.drops.CreatePositionsAttr().Set(Vt.Vec3fArray.FromNumpy(points.astype(np.float32)))
        self.drops.CreateScalesAttr().Set(Vt.Vec3fArray.FromNumpy(sizes.astype(np.float32)))
        self.drops.CreateOrientationsAttr().Set(Vt.QuathArray.FromNumpy(turns.astype(np.float16)))
