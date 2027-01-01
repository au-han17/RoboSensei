"""Several episodes in one simulator, which only a single thread may touch.

Every episode has a thread of its own: it waits for the next call of its agent and works it off as if it were alone.
Whatever it wants from the simulator goes through ``Floor``. The thread that runs ``serve`` answers questions one after
the other, and lets the robots of all episodes that have a command ready move in the same step of the simulation.

An episode that waits for its agent holds nobody up. All others get their next command ready before the simulation moves
on, so a robot is never slower because of who else is there.

Nor does one that waits for a picture. The cameras of all scenes are rendered at once, and several times for a picture,
so that nothing of the last movement is left in it. An episode whose robot has come to rest waits until that has been
done often enough. The others move on meanwhile, and what is rendered for their films counts as well.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import contextmanager
import faulthandler
from pathlib import Path
import threading
import time


def watchdog(file: Path, seconds: float) -> Callable[[], None]:
    """A function that has to be called again and again. If nobody does for so long, this program writes into ``file``
    where each of its threads stands, and ends. It does so even if the simulator blocks all of Python."""
    out, last = open(file, "w"), [float("-inf")]

    def alive() -> None:
        if time.monotonic() - last[0] > 1:
            last[0] = time.monotonic()
            faulthandler.dump_traceback_later(seconds, file=out, exit=True)

    return alive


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


SOON = 0.05  # seconds within which a robot that is about to move has its next command


class Floor:
    """``step({scene: message})`` sends these robots their commands, and returns whether it rendered what the cameras
    see. ``render()`` does only that, ``often`` times for a picture if nobody moves."""

    def __init__(self, step: Callable[[dict], bool | None], render: Callable[[], None] = lambda: None, often: int = 1):
        self.step, self.render, self.often, self.turn = step, render, often, threading.Condition()
        self.busy: set[int] = set()  # episodes whose next question or command is due any moment
        self.questions: list[Wish] = []
        self.commands: dict[int, Wish] = {}
        self.pictures: dict[int, list] = {}  # what a resting scene wants to see, and how many renderings it still needs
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

    def picture(self, scene: int, what: Callable):
        """What ``what()`` returns once the cameras have been rendered ``often`` times from now on."""
        wish = Wish(what)
        with self.turn:
            self.pictures[scene] = [wish, self.often]
            self.turn.notify_all()
        return wish.wait()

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

    def _all_set(self) -> bool:
        """Whether every robot that is about to move has its next command."""
        return bool(self.commands) and self.commands.keys() >= self.busy - self.pictures.keys()

    def _ready(self) -> bool:
        """Whether there is something to do at once. For pictures alone that is so if nobody is about to move."""
        return bool(self.questions) or self._all_set() or bool(self.pictures) and self.pictures.keys() >= self.busy

    def _next(self) -> tuple[list[Wish], dict[int, Wish], dict[int, list]] | None:
        """What to do now: questions to answer, or robots to move, and scenes that wait for a picture meanwhile. Nothing
        of this if nobody wants anything for a second, and None when all episodes are over."""
        until = time.monotonic() + 1.0
        with self.turn:
            while not self._ready():
                if self.over and not self.busy:
                    return None
                left = min(until - time.monotonic(), SOON if self.pictures else 1.0)
                if left <= 0 or not self.turn.wait(left) and self.pictures:
                    break
            questions, self.questions = self.questions, []
            if questions:
                return questions, {}, {}
            waiting = dict(self.pictures)  # whoever asks from now on gets what is rendered after that
            commands = {}
            if self._all_set():
                commands, self.commands = self.commands, {}
            return [], commands, waiting

    def _rendered(self, waiting: dict[int, list]) -> None:
        """The cameras have been rendered once more since these scenes came to rest."""
        for scene, place in waiting.items():
            place[1] -= 1
            if place[1] > 0:
                continue
            with self.turn:
                del self.pictures[scene]
            self._answer(place[0])

    def _answer(self, wish: Wish) -> None:
        try:
            wish.fulfil(wish.what())
        except Exception as error:  # it belongs to the episode that asked
            wish.fulfil(error=error)

    def serve(self, idle: Callable[[], None] = lambda: None, alive: Callable[[], None] = lambda: None) -> None:
        """``idle()`` is called about once a second while nobody wants anything, ``alive()`` before every piece of work
        as well."""
        while True:
            alive()
            if (work := self._next()) is None:
                return
            questions, commands, waiting = work
            for wish in questions:
                alive()
                self._answer(wish)
            if commands:
                error, rendered = None, False
                try:
                    rendered = self.step({scene: wish.what for scene, wish in commands.items()})
                except Exception as problem:
                    error = problem
                if rendered:
                    self._rendered(waiting)
                for wish in commands.values():
                    wish.fulfil(error=error)
            elif waiting:
                try:
                    self.render()
                except Exception as error:  # nobody gets a picture then
                    with self.turn:
                        for scene in waiting:
                            del self.pictures[scene]
                    for wish, _ in waiting.values():
                        wish.fulfil(error=error)
                else:
                    self._rendered(waiting)
            elif not questions:
                idle()
