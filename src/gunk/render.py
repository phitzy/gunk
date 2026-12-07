"""Terminal output: colours, typing effect and in-place animation frames."""

from __future__ import annotations

import sys
import time

from gunk import highlight
from gunk.generators.base import Frame

THEMES = {
    "green": "\033[32m",
    "amber": "\033[33m",
    "mono": "",
}
RESET = "\033[0m"


class Renderer:
    """Writes lines to a stream, usually the terminal.

    Handles the theme colour, highlighting, the typing effect and in-place
    animation frames. Colour and highlighting only apply when the stream is
    a terminal; files and pipes get plain text and no animation frames.
    """

    def __init__(self, theme: str = "green", speed: float = 0.0, color: bool = True,
                 stream=None, highlight: bool = True) -> None:
        """`speed` is the typing rate in characters per second (0 = instant).
        `stream` defaults to sys.stdout, looked up when the Renderer is made.
        """
        stream = stream if stream is not None else sys.stdout
        self.tty = stream.isatty()
        self.color = color and self.tty
        self.prefix = THEMES.get(theme, "") if self.color else ""
        self.highlight = highlight and self.color
        self.speed = speed  # characters per second; 0 = instant
        self.stream = stream
        self._frame_len = 0  # length of the frame currently on screen, 0 = none
        self._mid_line = False  # True while a line is being typed out

    def line(self, text: str) -> None:
        """Write one line. A Frame is drawn over the current line, or skipped outside
        a terminal. Anything else is typed out and ends the line.
        """
        if isinstance(text, Frame):
            self._frame(text)
            return
        if self._frame_len:
            # Finish the animated line: overwrite the last frame instantly.
            self._overwrite(text)
            self.stream.write("\n")
            self.stream.flush()
            return
        self._mid_line = True
        self._write(text, typed=True)
        self.stream.write("\n")
        self.stream.flush()
        self._mid_line = False

    def close(self) -> None:
        """Tidy up after an interruption: reset colours, and leave whatever was
        half-drawn (a frame, or a line cut off while typing) on screen, then move
        to a fresh line."""
        if self.color:
            self.stream.write(RESET)
        if self._frame_len or self._mid_line:
            self.stream.write("\n")
            self._frame_len = 0
            self._mid_line = False
        self.stream.flush()

    # ------------------------------------------------------------- internals
    def _frame(self, frame: Frame) -> None:
        """Draw a frame in place and pause for its delay. Does nothing outside a terminal."""
        if not self.tty:  # files and pipes only get finished lines
            return
        self._overwrite(frame)
        self.stream.flush()
        time.sleep(frame.delay)

    def _overwrite(self, text: str) -> None:
        """Go back to the start of the line and write `text` over what's there."""
        # Pad with spaces rather than an erase-line code, so leftovers from a
        # longer previous frame vanish on any terminal.
        pad = " " * max(0, self._frame_len - len(text))
        self.stream.write("\r")
        self._write(text, typed=False)
        self.stream.write(pad)
        self._frame_len = len(text) if isinstance(text, Frame) else 0

    def _write(self, text: str, typed: bool) -> None:
        """Write `text` in the theme colour with highlights.

        If `typed` and a typing rate is set, write one character at a time.
        """
        pieces = highlight.segments(text) if self.highlight else [(text, None)]
        styled = any(style for _, style in pieces)
        typing = typed and self.speed > 0
        if typing:
            # Pace against a deadline rather than sleeping a fixed time per character,
            # so the cost of writing and flushing doesn't slow the rate below --rate.
            delay = 1.0 / self.speed
            due = time.perf_counter()
        if self.prefix:
            self.stream.write(self.prefix)
        for chunk, style in pieces:
            if style:
                self.stream.write(highlight.STYLES[style])
            if typing:
                for ch in chunk:
                    self.stream.write(ch)
                    due += delay
                    ahead = due - time.perf_counter()
                    if ahead > 0:  # behind schedule: keep writing without a pause
                        self.stream.flush()
                        time.sleep(ahead)
            else:
                self.stream.write(chunk)
            if style:  # back to the plain theme colour
                self.stream.write(RESET + self.prefix)
        if self.prefix or styled:
            self.stream.write(RESET)
