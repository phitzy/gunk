from __future__ import annotations

from collections.abc import Iterator

from gunk import vocab
from gunk.generators.base import Generator


class ProgressGenerator(Generator):
    """'DECRYPTING [#####     ] 52%' bars."""

    name = "progress"
    description = "DECRYPTING [####    ] style progress bars"

    def lines(self) -> Iterator[str]:
        r = self.rng
        width = 30
        while True:
            label = f"{vocab.gerund(r.choice(vocab.VERBS)).upper()} {r.choice(vocab.NOUNS).upper()}"
            # TODO: render in-place with \r instead of one line per step
            for pct in range(0, 101, r.choice([10, 20, 25])):
                filled = width * pct // 100
                yield f"{label:<28} [{'#' * filled}{' ' * (width - filled)}] {pct:3d}%"
            yield ""
