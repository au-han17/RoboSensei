"""Exceptions raised by the process-evaluation compiler and runtime."""

from __future__ import annotations


class SpecError(ValueError):
    """A process spec is malformed or references something that does not exist."""

    def __init__(self, message: str, *, where: str = ""):
        self.where = where
        self.message = message
        super().__init__(f"{where}: {message}" if where else message)


class TraceError(ValueError):
    """A trace lacks data that a compiled spec needs."""
