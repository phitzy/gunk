"""Terminal output: colors and typewriter effect."""

from __future__ import annotations

import sys
import time

THEMES = {
    "green": "\033[32m",
    "amber": "\033[33m",
    "mono": "",
}
RESET = "\033[0m"


class Renderer:
    def __init__(self, theme: str = "green", speed: float = 0.0, color: bool = True,
                 stream=None) -> None:
        stream = stream if stream is not None else sys.stdout
        self.color = color and stream.isatty()
        self.prefix = THEMES.get(theme, "") if self.color else ""
        self.speed = speed  # characters per second; 0 = instant
        self.stream = stream

    def line(self, text: str) -> None:
        if self.prefix:
            self.stream.write(self.prefix)
        if self.speed > 0:
            delay = 1.0 / self.speed
            for ch in text:
                self.stream.write(ch)
                self.stream.flush()
                time.sleep(delay)
        else:
            self.stream.write(text)
        if self.prefix:
            self.stream.write(RESET)
        self.stream.write("\n")
        self.stream.flush()

    # TODO: highlight keywords (e.g. ACCESS GRANTED in bold red)
    # TODO: line-at-a-time jitter so it "feels" like real compile output
