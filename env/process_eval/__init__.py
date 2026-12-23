"""Old name of the ``kata`` package, kept so that the draft tasks in ``task/RoboDojo/next_gen`` still run."""

import importlib
import pkgutil
import sys

import kata

for _module in pkgutil.iter_modules(kata.__path__):
    if _module.name != "__main__":
        sys.modules[f"{__name__}.{_module.name}"] = importlib.import_module(f"kata.{_module.name}")
