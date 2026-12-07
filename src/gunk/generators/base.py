from __future__ import annotations

import random
from collections.abc import Iterator


class Generator:
    """A generator yields lines of fake output forever (or until it decides to stop)."""

    name: str = "base"
    description: str = ""

    def __init__(self, rng: random.Random) -> None:
        self.rng = rng

    def lines(self) -> Iterator[str]:
        raise NotImplementedError
