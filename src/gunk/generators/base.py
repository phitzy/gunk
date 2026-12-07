"""Building blocks shared by all generators: the Generator base class, the
Text and Frame line types, and helpers for building and counting lines.
"""

from __future__ import annotations

import random
from collections.abc import Iterable, Iterator


Span = tuple[int, int, str]  # (start, end, style name from gunk.highlight.STYLES)


class Text(str):
    """A line with style marks the generator knows about, e.g. which bytes are secrets.

    Behaves exactly like str; `spans` only matters to the renderer.
    """

    spans: tuple[Span, ...]

    def __new__(cls, text: str, spans: Iterable[Span] = ()) -> Text:
        """Make a Text from `text` and its style spans."""
        obj = super().__new__(cls, text)
        obj.spans = tuple(spans)
        return obj


class Frame(Text):
    """An in-progress line, such as a progress bar at 37%.

    In a terminal the renderer draws each Frame over the current line and then
    pauses for `delay` seconds; the next plain str replaces it as the finished
    line. When output goes to a file or pipe, frames are skipped entirely.
    Frames don't count towards --lines.
    """

    delay: float

    def __new__(cls, text: str, delay: float = 0.05, spans: Iterable[Span] = ()) -> Frame:
        """Make a Frame that stays on screen for `delay` seconds before the next line."""
        obj = super().__new__(cls, text, spans)
        obj.delay = delay
        return obj


def compose(parts: Iterable[tuple[str, str | None]]) -> Text:
    """Join (text, style-or-None) parts into one Text, merging neighbouring same-style parts."""
    out: list[str] = []
    spans: list[list] = []
    pos = 0
    for text, style in parts:
        if style and text:
            if spans and spans[-1][2] == style and spans[-1][1] == pos:
                spans[-1][1] = pos + len(text)
            else:
                spans.append([pos, pos + len(text), style])
        out.append(text)
        pos += len(text)
    return Text("".join(out), [tuple(s) for s in spans])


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
        """Keep the random source. Take all randomness from self.rng so --seed repeats runs."""
        self.rng = rng

    def lines(self) -> Iterator[str]:
        """Yield lines forever: plain str, Text for styled lines, Frame for animation steps."""
        raise NotImplementedError

    def units(self) -> Iterator[list[str]]:
        """Lines grouped into pieces that mix mode won't split, e.g. a whole function.

        Default: every line is its own unit, so mix mode may cut anywhere (except
        mid-animation; see mixed() in cli.py). Override to keep things together.
        """
        for line in self.lines():
            yield [line]
