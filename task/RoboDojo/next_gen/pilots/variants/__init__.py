"""Variants of the tasks: the same scenes, instruction and scoring, and something more that happens meanwhile.

A variant is a module of this folder. Its name, which has no underscore, is the one that ``campaign.py --variants`` takes;
files with an underscore in their name belong to a variant and are none themselves. It has

    knows(name)      whether it does anything in the task called ``name``
    on(task, name)   the class of that task with all that the variant needs in the scene; its method ``companion`` returns
                     what goes along with an episode (``start``, ``thought``, ``moved_on``, ``again``, ``noted``, ``report``)
    notices(folder)  for the logs: what it put before the robot in a finished episode, and what came of it

Every simulator can play every variant: which one an episode gets is part of its order.
"""

from importlib import import_module
from pathlib import Path


def names() -> list[str]:
    files = (path.stem for path in Path(__file__).parent.glob("*.py"))
    return sorted(name for name in files if "_" not in name)


def module(name: str):
    return import_module(f"{__name__}.{name}")


def knows(variant: str, name: str) -> bool:
    """Whether the task called ``name`` can be played like this. The empty variant is the task as it is."""
    return not variant or (variant in names() and module(variant).knows(name))


def dress(task: type, name: str) -> type:
    """The class of a task, ready for all its variants."""
    for variant in names():
        if module(variant).knows(name):
            task = module(variant).on(task, name)
    return task
