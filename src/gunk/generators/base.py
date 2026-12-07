from __future__ import annotations

import random
from collections.abc import Iterable, Iterator


class Frame(str):
    """An in-progress line, such as a progress bar at 37%.

    In a terminal the renderer draws each Frame over the current line and then
    pauses for `delay` seconds; the next plain str replaces it as the finished
    line. When output goes to a file or pipe, frames are skipped entirely.
    Frames don't count towards --lines.
    """

    delay: float

    def __new__(cls, text: str, delay: float = 0.05) -> Frame:
        obj = super().__new__(cls, text)
        obj.delay = delay
        return obj


def take_lines(stream: Iterable[str], n: int) -> Iterator[str]:
    """Like itertools.islice, but counts only finished lines, never Frames.

    Stops right after the nth finished line, so it never ends mid-animation.
    """
    if n <= 0:
        return
    count = 0
    for line in stream:
        yield line
        if not isinstance(line, Frame):
            count += 1
            if count >= n:
                return


class Generator:
    """A generator yields lines of fake output forever.

    Lines are plain str, or Frame for animation steps that get overwritten.
    """

    name: str = "base"
    description: str = ""

    def __init__(self, rng: random.Random) -> None:
        self.rng = rng

    def lines(self) -> Iterator[str]:
        raise NotImplementedError
