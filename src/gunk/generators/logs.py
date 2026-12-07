from __future__ import annotations

from collections.abc import Iterator

from gunk import vocab
from gunk.generators.base import Generator


class LogGenerator(Generator):
    """'[+] Bypassing firewall on 203.0.113.7...' style status lines."""

    name = "logs"
    description = "scrolling [+] status and intrusion log lines"

    def lines(self) -> Iterator[str]:
        r = self.rng
        while True:
            tag = r.choice(["[+]", "[*]", "[!]", "[ OK ]"])
            verb = vocab.gerund(r.choice(vocab.VERBS)).capitalize()
            yield (f"{tag} {verb} {r.choice(vocab.ADJECTIVES)} "
                   f"{r.choice(vocab.NOUNS)} on {vocab.fake_host(r)} ({vocab.fake_ip(r)})...")
            # TODO: timestamps, fake PIDs, occasional "ACCESS DENIED" then retry
