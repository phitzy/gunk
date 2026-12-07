"""The shutdown sequence played when the user presses Ctrl+C."""

from __future__ import annotations

import random
from collections.abc import Iterator

from gunk.generators.base import Frame

SPINNER = "|/-\\"
STEPS = ["Wiping session keys", "Closing {n} tunnels", "Scrubbing logs",
         "Killing backdoor", "Zeroing memory", "Dropping proxy chain"]


def ending(rng: random.Random) -> Iterator[str]:
    """A short 'cleaning up' sequence ending in CONNECTION TERMINATED. Takes about a second."""
    yield ""
    yield "[!] Interrupt received: aborting session"
    for step in rng.sample(STEPS, 3):
        text = f"[*] {step.format(n=rng.randint(2, 9))} ".ljust(36, ".")
        for spin in range(rng.randint(3, 6)):
            yield Frame(f"{text} {SPINNER[spin % 4]}", delay=0.05)
        yield f"{text} [ OK ]"
    yield "[-] CONNECTION TERMINATED"
