from __future__ import annotations

from collections.abc import Iterator

from gunk.generators.base import Generator


class HexdumpGenerator(Generator):
    """xxd-style rows of random bytes."""

    name = "hex"
    description = "xxd-style hex dumps of random memory"

    def lines(self) -> Iterator[str]:
        offset = self.rng.randrange(0, 0xFFFF) & ~0xF
        while True:
            data = bytes(self.rng.randrange(256) for _ in range(16))
            hexpart = " ".join(data[i:i + 2].hex() for i in range(0, 16, 2))
            text = "".join(chr(b) if 32 <= b < 127 else "." for b in data)
            yield f"{offset:08x}: {hexpart}  {text}"
            offset += 16
