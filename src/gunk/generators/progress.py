"""Animated progress output: bars, spinners, checklists and brute-force counters.

Animation steps are yielded as Frame (drawn in place, skipped in files); each
scene ends with a plain line showing the finished state. Plain ASCII only, so
output is safe on any terminal or file encoding.
"""

from __future__ import annotations

from collections.abc import Iterator

from gunk import vocab
from gunk.generators.base import Frame, Generator

BAR_WIDTH = 30
BAR_STYLES = [("#", "."), ("=", " "), ("|", "-"), ("*", " ")]
SPINNER = "|/-\\"

TASKS = ["Decrypting", "Uploading", "Downloading", "Compiling", "Injecting", "Extracting",
         "Bypassing", "Rerouting", "Cracking", "Overwriting", "Mirroring", "Defragmenting"]
TARGETS = ["mainframe", "satellite uplink", "vault index", "kernel modules", "firewall rules",
           "payload", "user database", "audit logs", "backup tapes", "camera feeds",
           "blueprints.zip", "core memory"]
UNITS = [("KB", 1), ("MB", 1), ("GB", 1), ("TB", 0.05)]
FAILURES = ["CHECKSUM MISMATCH", "CONNECTION RESET", "TRACE DETECTED", "KEY REJECTED",
            "SECTOR UNREADABLE"]


class ProgressGenerator(Generator):
    """Yields progress scenes, one after another."""

    name = "progress"
    description = "animated progress bars, spinners and key crackers"

    def lines(self) -> Iterator[str]:
        """Yield scenes forever, sometimes separated by blank lines."""
        r = self.rng
        scenes = [self._bar, self._bar, self._checklist, self._bruteforce]
        while True:
            yield from r.choice(scenes)()
            if r.random() < 0.5:
                yield ""

    # ------------------------------------------------------------- progress bar
    def _bar(self) -> Iterator[str]:
        """A progress bar from 0 to 100%. It may fail once and retry, or hang at 99%."""
        r = self.rng
        label = f"{r.choice(TASKS)} {r.choice(TARGETS)}"
        fill, empty = r.choice(BAR_STYLES)
        unit, scale = r.choice(UNITS)
        total = r.uniform(5, 999) * scale
        speed = total / r.uniform(3, 30)  # units per simulated second

        def render(pct: float, note: str) -> str:
            """The bar line at `pct` percent, followed by `note`."""
            filled = int(BAR_WIDTH * pct / 100)
            bar = fill * filled + empty * (BAR_WIDTH - filled)
            return f"{label:<30} [{bar}] {pct:5.1f}%  {note}"

        def eta(pct: float) -> str:
            """Size done, total size and time left, at `pct` percent."""
            secs = int(total * (100 - pct) / 100 / speed)
            return f"{total * pct / 100:7.1f}/{total:.1f} {unit}  ETA {secs // 60:02d}:{secs % 60:02d}"

        pct = 0.0
        failed = r.random() < 0.15 # fail once, then retry from where it broke
        fail_at = r.uniform(30, 90)
        stall = r.random() < 0.3  # hang at 99% for a moment
        while pct < 100:
            pct = min(100.0, pct + r.uniform(0.5, 6))
            if failed and pct >= fail_at:
                yield render(fail_at, f"{r.choice(FAILURES)}")
                yield f"{'':30} [!] retrying from {fail_at:.1f}%..."
                pct, failed = fail_at, False
                continue
            if stall and pct >= 99:
                for _ in range(r.randint(8, 20)):
                    yield Frame(render(99.0, eta(99.0)), delay=0.12)
                stall = False
            if pct < 100:
                yield Frame(render(pct, eta(pct)), delay=r.uniform(0.02, 0.09))
        yield render(100.0, f"{total:.1f} {unit} done")

    # ---------------------------------------------------------------- checklist
    def _checklist(self) -> Iterator[str]:
        """A header, then 3-6 numbered steps that each spin before showing a status."""
        r = self.rng
        yield f"[*] {r.choice(['Deploying', 'Arming', 'Staging', 'Initialising'])} " \
              f"{r.choice(vocab.ADJECTIVES)} {r.choice(vocab.NOUNS)} on {vocab.fake_host(r)}"
        steps = r.randint(3, 6)
        for i in range(1, steps + 1):
            task = (f"{vocab.gerund(r.choice(vocab.VERBS)).capitalize()} "
                    f"{r.choice(vocab.NOUNS)}")
            text = f"    [{i}/{steps}] {task} ".ljust(44, ".")
            for spin in range(r.randint(6, 25)):
                yield Frame(f"{text} {SPINNER[spin % 4]}", delay=0.06)
            status = r.choices(["[ OK ]", "[WARN]", "[SKIP]"], weights=[8, 1, 1])[0]
            yield f"{text} {status}"
        yield f"[+] Done: {steps} steps in {r.uniform(0.4, 9.9):.1f}s"

    # ------------------------------------------------------------- brute force
    def _bruteforce(self) -> Iterator[str]:
        """Random keys flicker past with a rising count until there's a MATCH."""
        r = self.rng
        bits = r.choice([32, 40, 48])
        space = 2 ** bits
        target = vocab.fake_hex(r, 16)
        yield f"[*] Brute-forcing {bits}-bit key for hash {target}"
        tried = 0
        answer_at = r.randint(space // 50, space // 3)
        frames = r.randint(25, 60)
        width = len(f"{space:,}")
        for i in range(frames):
            tried = answer_at * (i + 1) // (frames + 1)
            key = r.randrange(space)
            yield Frame(f"    trying 0x{key:0{bits // 4}x}  [{tried:>{width},} / {space:,}]  "
                        f"{tried / space * 100:5.2f}%", delay=0.04)
        found = f"0x{r.randrange(space):0{bits // 4}x}"
        yield (f"    MATCH  {found}  [{answer_at:>{width},} / {space:,}]  "
               f"{answer_at / space * 100:5.2f}%")
        yield f"[+] Key recovered: {found}"
