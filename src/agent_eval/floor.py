"""Several episodes in one simulator, which only a single thread may touch.

Every episode has a thread of its own: it waits for the next call of its agent and works it off as if it were alone.
Whatever it wants from the simulator goes through ``Floor``. The thread that runs ``serve`` answers questions one after
the other, and lets the robots of all episodes that have a command ready move in the same step of the simulation.

An episode that waits for its agent holds nobody up. All others get their next command ready before the simulation moves
on, so a robot is never slower because of who else is there.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import contextmanager
import threading


class Wish:
    def __init__(self, what):
        self.what, self.answer, self.error, self.done = what, None, None, threading.Event()

    def fulfil(self, answer=None, error: BaseException | None = None) -> None:
        self.answer, self.error = answer, error
        self.done.set()

    def wait(self):
        self.done.wait()
        if self.error is not None:
            raise self.error
        return self.answer


class Floor:
    """``step({scene: message})`` sends these robots their commands, and returns what became of each of them."""

    def __init__(self, step: Callable[[dict], None]):
        self.step, self.turn = step, threading.Condition()
        self.busy: set[int] = set()  # episodes whose next question or command is due any moment
        self.questions: list[Wish] = []
        self.commands: dict[int, Wish] = {}
        self.over = False

    # For the threads of the episodes ------------------------------------------------------------------------

    def ask(self, what: Callable):
        """What ``what()`` returns when the thread of the simulator calls it."""
        wish = Wish(what)
        with self.turn:
            self.questions.append(wish)
            self.turn.notify_all()
        return wish.wait()

    def command(self, scene: int, message) -> None:
        """Returns when the robot of this scene has carried out the command."""
        wish = Wish(message)
        with self.turn:
            self.commands[scene] = wish
            self.turn.notify_all()
        wish.wait()

    def begin(self, scene: int) -> None:
        with self.turn:
            self.busy.add(scene)

    def end(self, scene: int) -> None:
        with self.turn:
            self.busy.discard(scene)
            self.turn.notify_all()

    @contextmanager
    def away(self, scene: int):
        """While an episode waits for something outside of the simulator."""
        self.end(scene)
        try:
            yield
        finally:
            self.begin(scene)

    def leave(self) -> None:
        """No more episodes: ``serve`` returns once nobody wants anything."""
        with self.turn:
            self.over = True
            self.turn.notify_all()

    # For the thread of the simulator ------------------------------------------------------------------------

    def _ready(self) -> bool:
        return bool(self.questions) or bool(self.commands) and self.commands.keys() >= self.busy

    def serve(self, idle: Callable[[], None] = lambda: None) -> None:
        """``idle()`` is called about once a second while nobody wants anything."""
        while True:
            with self.turn:
                if not self.turn.wait_for(lambda: self._ready() or self.over and not self.busy, timeout=1.0):
                    idle()
                    continue
                if not self._ready():
                    return
                questions, self.questions = self.questions, []
                commands = {}
                if not questions:
                    commands, self.commands = self.commands, {}
            for wish in questions:
                try:
                    wish.fulfil(wish.what())
                except Exception as error:  # it belongs to the episode that asked
                    wish.fulfil(error=error)
            if commands:
                error = None
                try:
                    self.step({scene: wish.what for scene, wish in commands.items()})
                except Exception as problem:
                    error = problem
                for wish in commands.values():
                    wish.fulfil(error=error)
