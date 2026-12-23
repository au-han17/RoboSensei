"""Exact solvers behind the plan oracles.

Every oracle in :mod:`env.process_eval.oracles` scores a decision the robot had to *find*
against an optimum the evaluator can *verify* by exhaustive or dynamic-programming search.
The instances are table-top sized (a handful of objects), so exactness is cheap.  These
functions are pure: no trace, no spec.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Sequence
from fractions import Fraction
from functools import cache, lru_cache
from itertools import permutations
import math
import re

import numpy as np

from env.process_eval.errors import SpecError

MAX_TOUR = 10
MAX_SLOTS = 12
MAX_PERMUTED = 7
BFS_LIMIT = 400_000

State = tuple[tuple[tuple[int, ...], ...], frozenset[int]]


def norm_regret(observed: float | None, optimal: float, reference: float) -> float:
    """Regret normalised between the optimum (0) and a reference decision (1)."""
    if observed is None or not math.isfinite(observed):
        return 1.0
    span = reference - optimal
    indifferent = max(1e-9, 0.02 * abs(optimal))
    if span <= indifferent:  # nothing at stake: the reference is as good as the optimum
        return 0.0 if observed <= optimal + indifferent else 1.0
    return float(min(1.0, max(0.0, (observed - optimal) / span)))


# --------------------------------------------------------------------------------------
# touring


def path_cost(order: Sequence[int], start: Sequence[float], dist: np.ndarray) -> float:
    """Length of the open path start -> order[0] -> order[1] -> ..."""
    if not order:
        return 0.0
    total = float(start[order[0]])
    for a, b in zip(order[:-1], order[1:], strict=True):
        total += float(dist[a][b])
    return total


def best_path(start: Sequence[float], dist: np.ndarray) -> tuple[float, list[int]]:
    """Shortest open path through all nodes (Held-Karp). ``start[j]`` is the cost to reach j first."""
    count = len(start)
    if count == 0:
        return 0.0, []
    if count > MAX_TOUR:
        raise SpecError(f"tour oracles support at most {MAX_TOUR} items, got {count}")
    dist = np.asarray(dist, dtype=float)
    size = 1 << count
    best = np.full((size, count), np.inf)
    parent = np.full((size, count), -1, dtype=int)
    for j in range(count):
        best[1 << j][j] = float(start[j])
    for mask in range(size):
        for j in range(count):
            base = best[mask][j]
            if not (mask >> j) & 1 or not np.isfinite(base):
                continue
            for k in range(count):
                if (mask >> k) & 1:
                    continue
                nxt = mask | (1 << k)
                cost = base + dist[j][k]
                if cost < best[nxt][k]:
                    best[nxt][k] = cost
                    parent[nxt][k] = j
    mask = size - 1
    end = int(np.argmin(best[mask]))
    total = float(best[mask][end])
    order = []
    node = end
    while node >= 0:
        order.append(node)
        prev = int(parent[mask][node])
        mask ^= 1 << node
        node = prev
    return total, order[::-1]


def random_path_cost(start: Sequence[float], dist: np.ndarray) -> float:
    """Expected length of the open path for a uniformly random visiting order (closed form)."""
    count = len(start)
    if count == 0:
        return 0.0
    dist = np.asarray(dist, dtype=float)
    off_diagonal = float(dist.sum() - np.trace(dist))
    return float(np.mean(start)) + off_diagonal / count


# --------------------------------------------------------------------------------------
# assignment


def best_assignment(cost: np.ndarray, *, maximize: bool = False) -> tuple[float, list[int]]:
    """Optimal injective assignment of rows (items) to columns (slots); ``inf`` forbids a pair.

    Returns ``(inf, [])`` when no complete assignment exists.
    """
    cost = np.asarray(cost, dtype=float)
    if cost.size == 0 or cost.shape[0] == 0:
        return 0.0, []
    items, slots = cost.shape
    if items > slots:
        return math.inf, []
    if slots > MAX_SLOTS:
        raise SpecError(f"assignment oracles support at most {MAX_SLOTS} slots, got {slots}")
    sign = -1.0 if maximize else 1.0
    size = 1 << slots
    best = [math.inf] * size
    choice = [-1] * size
    best[0] = 0.0
    for mask in range(size):
        base = best[mask]
        if not math.isfinite(base):
            continue
        item = bin(mask).count("1")
        if item >= items:
            continue
        for slot in range(slots):
            if (mask >> slot) & 1 or not math.isfinite(cost[item][slot]):
                continue
            nxt = mask | (1 << slot)
            value = base + sign * cost[item][slot]
            if value < best[nxt]:
                best[nxt] = value
                choice[nxt] = slot
    finals = [mask for mask in range(size) if bin(mask).count("1") == items and math.isfinite(best[mask])]
    if not finals:
        return math.inf, []
    mask = min(finals, key=lambda m: best[m])
    total = sign * best[mask]
    assignment = [0] * items
    for item in range(items - 1, -1, -1):
        slot = choice[mask]
        assignment[item] = slot
        mask ^= 1 << slot
    return float(total), assignment


# --------------------------------------------------------------------------------------
# stacking / slot domains (Tower of Hanoi, blocks world, swap-with-buffer, sorting on mats)


def stack_distance(
    state: State,
    goal: Callable[[State], bool],
    *,
    capacity: Sequence[int],
    sizes: Sequence[float] | None,
    buffer: bool,
    limit: int = BFS_LIMIT,
) -> int | None:
    """Fewest single-item moves from ``state`` to a goal state (breadth-first search).

    ``state`` is ``(pegs, table)``: each peg lists its items bottom to top, ``table`` holds
    loose items.  A move takes the top item of a peg (or a loose item) and puts it on
    another peg -- or on the table when ``buffer`` is allowed.  With ``sizes`` given, an
    item may only go onto a larger one.  Returns ``None`` when the goal is unreachable.
    """
    if goal(state):
        return 0
    seen = {state}
    frontier: deque[tuple[State, int]] = deque([(state, 0)])
    while frontier:
        current, depth = frontier.popleft()
        for nxt in _stack_moves(current, capacity, sizes, buffer):
            if nxt in seen:
                continue
            if goal(nxt):
                return depth + 1
            seen.add(nxt)
            if len(seen) > limit:
                return None
            frontier.append((nxt, depth + 1))
    return None


def _stack_moves(state: State, capacity: Sequence[int], sizes: Sequence[float] | None, buffer: bool):
    pegs, table = state
    movers: list[tuple[int, int]] = [(item, -1) for item in sorted(table)]
    movers += [(peg[-1], index) for index, peg in enumerate(pegs) if peg]
    for item, source in movers:
        for target, peg in enumerate(pegs):
            if target == source or len(peg) >= capacity[target]:
                continue
            if sizes is not None and peg and sizes[item] >= sizes[peg[-1]]:
                continue
            new_pegs = list(pegs)
            if source >= 0:
                new_pegs[source] = pegs[source][:-1]
            new_pegs[target] = (*peg, item)
            yield (tuple(new_pegs), table - {item} if source < 0 else table)
        if buffer and source >= 0:
            new_pegs = list(pegs)
            new_pegs[source] = pegs[source][:-1]
            yield (tuple(new_pegs), table | {item})


# --------------------------------------------------------------------------------------
# tic-tac-toe

_LINES = ((0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6))


def ttt_winner(board: tuple[int, ...]) -> int:
    """0 = nobody, 1 = the robot, 2 = the opponent."""
    for a, b, c in _LINES:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]
    return 0


@cache
def ttt_value(board: tuple[int, ...], mover: int) -> int:
    """Game value for player 1 (the robot) under optimal play by both sides: 1 / 0 / -1."""
    winner = ttt_winner(board)
    if winner:
        return 1 if winner == 1 else -1
    empty = [index for index, cell in enumerate(board) if not cell]
    if not empty:
        return 0
    values = []
    for index in empty:
        child = list(board)
        child[index] = mover
        values.append(ttt_value(tuple(child), 3 - mover))
    return max(values) if mover == 1 else min(values)


# --------------------------------------------------------------------------------------
# scheduling


def flow_shop_makespan(order: Sequence[int], first: Sequence[float], second: Sequence[float]) -> float:
    """Makespan of a two-machine flow shop (every job visits machine A then machine B)."""
    done_a = done_b = 0.0
    for job in order:
        done_a += first[job]
        done_b = max(done_b, done_a) + second[job]
    return done_b


def permutation_extremes(count: int, cost: Callable[[tuple[int, ...]], float], prefix: Sequence[int] = ()):
    """(min, max, mean) of ``cost`` over all orders that start with ``prefix``."""
    rest = [index for index in range(count) if index not in prefix]
    if len(rest) > MAX_PERMUTED:
        raise SpecError(f"ordering oracles enumerate at most {MAX_PERMUTED} open jobs, got {len(rest)}")
    values = [cost((*prefix, *tail)) for tail in permutations(rest)]
    return min(values), max(values), sum(values) / len(values)


def list_schedule_makespan(
    order: Sequence[int],
    durations: Sequence[float],
    parents: Sequence[Sequence[int]],
    arms: Sequence[str],
) -> float:
    """Makespan of greedy list scheduling on two arms with precedence constraints.

    Jobs are started in ``order``; a job whose parents are not finished is deferred until
    they are.  ``arms[j]`` is ``left``, ``right``, ``any`` (earliest free arm), ``both`` or
    ``none`` (a process that runs by itself, e.g. a toaster).
    """
    free = {"left": 0.0, "right": 0.0}
    finish: dict[int, float] = {}
    pending = list(order)
    while pending:
        for position, job in enumerate(pending):
            if all(parent in finish for parent in parents[job]):
                break
        else:  # cyclic precedence: nothing can start
            return math.inf
        pending.pop(position)
        ready = max((finish[parent] for parent in parents[job]), default=0.0)
        arm = arms[job]
        if arm == "none":  # a machine job (toasting, waiting): needs no arm, only its predecessors
            finish[job] = ready + durations[job]
            continue
        if arm == "both":
            begin = max(ready, free["left"], free["right"])
            free["left"] = free["right"] = begin + durations[job]
        else:
            chosen = min(free, key=free.get) if arm == "any" else arm
            begin = max(ready, free[chosen])
            free[chosen] = begin + durations[job]
        finish[job] = begin + durations[job]
    return max(finish.values(), default=0.0)


def best_pick_value(
    arrivals: Sequence[float],
    values: Sequence[float],
    *,
    window: float,
    service: float | Sequence[float],
    arms: int,
) -> float:
    """Largest total value of items that can be picked from a moving belt.

    Item ``i`` is reachable during ``[arrivals[i], arrivals[i] + window]`` and picking it keeps
    an arm busy for ``service`` seconds (one number, or one per item).
    """
    busy = [float(service)] * len(values) if isinstance(service, int | float) else [float(s) for s in service]
    if len(busy) != len(values):
        raise SpecError("belt-picking oracle needs one service time per item")
    candidates = [index for index, value in enumerate(values) if value > 0]
    if len(candidates) > 14:
        raise SpecError("belt-picking oracle supports at most 14 valuable items")
    best = 0.0
    for mask in range(1 << len(candidates)):
        chosen = sorted((candidates[i] for i in range(len(candidates)) if (mask >> i) & 1), key=lambda i: arrivals[i])
        free = [0.0] * arms
        feasible = True
        for index in chosen:
            arm = min(range(arms), key=lambda a: free[a])
            begin = max(free[arm], arrivals[index])
            if begin > arrivals[index] + window:
                feasible = False
                break
            free[arm] = begin + busy[index]
        if feasible:
            best = max(best, float(sum(values[i] for i in chosen)))
    return best


def surviving_value(
    chosen: Sequence[int], values: Sequence[float], conflicts: Sequence[tuple[int, int, int]] = ()
) -> float:
    """Value of a packed set: the sum of its values, less the loser of every conflict packed together."""
    members = set(chosen)
    lost = {loser for a, b, loser in conflicts if a in members and b in members}
    return float(sum(values[i] for i in members if i not in lost))


def best_knapsack(
    sizes: Sequence[float],
    values: Sequence[float],
    capacity: float,
    conflicts: Sequence[tuple[int, int, int]] = (),
) -> tuple[float, list[int]]:
    """Most valuable subset whose sizes fit into ``capacity`` (exhaustive; table-top sized).

    ``conflicts`` are ``(a, b, loser)`` triples: when both a and b are packed, the loser is worth nothing.
    """
    count = len(sizes)
    if count > 16:
        raise SpecError("knapsack oracle supports at most 16 items")
    best_value, best_set = 0.0, []
    for mask in range(1 << count):
        chosen = [index for index in range(count) if (mask >> index) & 1]
        if sum(sizes[i] for i in chosen) > capacity + 1e-9:
            continue
        value = surviving_value(chosen, values, conflicts)
        if value > best_value + 1e-12:
            best_value, best_set = value, chosen
    return best_value, best_set


def best_partition(sizes: Sequence[float], side_a: Sequence[int] = (), side_b: Sequence[int] = ()) -> float:
    """Smallest |sum(A) - sum(B)| over all ways to finish a two-pile split.

    ``side_a`` / ``side_b`` are the items already committed to a pile; the rest is free.
    """
    count = len(sizes)
    if count > 16:
        raise SpecError("partition oracle supports at most 16 items")
    fixed = set(side_a) | set(side_b)
    rest = [index for index in range(count) if index not in fixed]
    base_a = sum(sizes[i] for i in side_a)
    base_b = sum(sizes[i] for i in side_b)
    best = math.inf
    for mask in range(1 << len(rest)):
        extra_a = sum(sizes[item] for bit, item in enumerate(rest) if (mask >> bit) & 1)
        extra_b = sum(sizes[item] for bit, item in enumerate(rest) if not (mask >> bit) & 1)
        best = min(best, abs((base_a + extra_a) - (base_b + extra_b)))
    return float(best)


@lru_cache(maxsize=256)
def mean_partition(sizes: tuple[float, ...]) -> float:
    """Mean |sum(A) - sum(B)| over all two-pile splits: what a split made without looking leaves."""
    count = len(sizes)
    if count > 16:
        raise SpecError("partition oracle supports at most 16 items")
    total = sum(sizes)
    gaps = [
        abs(total - 2.0 * sum(sizes[bit] for bit in range(count) if (mask >> bit) & 1)) for mask in range(1 << count)
    ]
    return float(sum(gaps) / len(gaps))


_EQUATION_OPS = {"x": "*", "X": "*", "×": "*", "÷": "/", ":": "/", "−": "-"}
_EQUATION_RE = re.compile(r"\d+|[+\-*/]")


def _side_value(text: str) -> Fraction | None:
    """Value of one side of an equation (integers, + - * /, usual precedence); None if malformed."""
    tokens = _EQUATION_RE.findall(text)
    if not tokens or "".join(tokens) != text or len(tokens) % 2 == 0:
        return None
    if any((index % 2 == 0) != token.isdigit() for index, token in enumerate(tokens)):
        return None
    terms: list[Fraction] = [Fraction(int(tokens[0]))]
    signs: list[int] = [1]
    for operator, number in zip(tokens[1::2], tokens[2::2], strict=True):
        value = Fraction(int(number))
        if operator == "*":
            terms[-1] *= value
        elif operator == "/":
            if value == 0:
                return None
            terms[-1] /= value
        else:
            terms.append(value)
            signs.append(1 if operator == "+" else -1)
    return sum((sign * term for sign, term in zip(signs, terms, strict=True)), Fraction(0))


def equation_holds(tokens: Sequence[str]) -> bool:
    """Do the tiles, read left to right, form a true equation? Adjacent digits form one number."""
    text = "".join(_EQUATION_OPS.get(str(token), str(token)) for token in tokens)
    sides = text.split("=")
    if len(sides) < 2:
        return False
    values = [_side_value(side) for side in sides]
    return all(value is not None for value in values) and len(set(values)) == 1


# --------------------------------------------------------------------------------------
# counting


def coin_change_min(values: Sequence[int], target: int) -> int | None:
    """Fewest presses/coins of the given denominations that sum to ``target``."""
    if target < 0:
        return None
    best: list[float] = [0.0] + [math.inf] * target
    for amount in range(1, target + 1):
        for value in values:
            if 0 < value <= amount and best[amount - value] + 1 < best[amount]:
                best[amount] = best[amount - value] + 1
    return None if not math.isfinite(best[target]) else int(best[target])


Spot = tuple[float, ...] | None  # where a hand is; None = not placed yet, its first note is free
FREE_HANDS: tuple[Spot, Spot] = (None, None)


def two_hand_cost(
    positions: np.ndarray, sequence: Sequence[int], hands: Sequence[int], start: tuple[Spot, Spot] = FREE_HANDS
) -> tuple[float, tuple[Spot, Spot]]:
    """Travel of two hands playing ``sequence`` with the given hand per note (0 = left, 1 = right).

    Returns the travel and where the hands ended. A hand's approach to its first note is free.
    """
    current: list[Spot] = list(start)
    total = 0.0
    for note, hand in zip(sequence, hands, strict=False):
        target = tuple(float(v) for v in positions[note])
        if current[hand] is not None:
            total += math.dist(current[hand], target)
        current[hand] = target
    return total, (current[0], current[1])


def two_hand_best(positions: np.ndarray, sequence: Sequence[int], start: tuple[Spot, Spot] = FREE_HANDS) -> float:
    """Least total hand travel to play ``sequence`` with two hands (dynamic programme)."""
    states: dict[tuple[Spot, Spot], float] = {tuple(start): 0.0}
    for note in sequence:
        target = tuple(float(v) for v in positions[note])
        nxt: dict[tuple[Spot, Spot], float] = {}
        for (left, right), cost in states.items():
            for hand, moved in ((0, left), (1, right)):
                state = (target, right) if hand == 0 else (left, target)
                value = cost + (0.0 if moved is None else math.dist(moved, target))
                if value < nxt.get(state, math.inf):
                    nxt[state] = value
        states = nxt
    return min(states.values()) if states else 0.0
