"""Command-line entry point for gunk."""

from __future__ import annotations

import argparse
import errno
import os
import random
import sys
from collections.abc import Iterator

from gunk import __version__
from gunk.ending import ending
from gunk.generators import REGISTRY, Generator
from gunk.generators.base import Frame, take_lines
from gunk.generators.code import CodeGenerator
from gunk.render import THEMES, Renderer

PROG = "gunk"
FLAVORS = ["c", "python", "asm"]

DESCRIPTION = f"""\
{PROG} {__version__}: movie-style "hacker" text for your terminal.

Prints endless, harmless gibberish that looks like hacking: fake code,
scrolling logs, hex dumps and progress bars. It is text only and never runs
anything; every IP address and hostname belongs to a reserved range that
points nowhere.
"""

EPILOG = f"""\
styles:
{{styles}}

examples:
  {PROG}                                mix of all styles, forever (Ctrl+C to stop)
  {PROG} -s code -f c -r 600            C code typed out at 600 chars/sec
  {PROG} -s logs -t amber               amber log lines
  {PROG} -n 100 --seed 42               same 100 lines every time
  {PROG} -s hex --no-color > dump.txt   save a hex dump to a file

Colour is off automatically when output is not a terminal or NO_COLOR is set.
"""


class _HelpFormatter(argparse.RawDescriptionHelpFormatter):
    """Keep our hand-formatted description/epilog, and give options a wider column."""

    def __init__(self, prog: str) -> None:
        """Cap the width at 100 columns so the help stays readable on wide terminals."""
        super().__init__(prog, max_help_position=30, width=min(100, _term_width()))


def _term_width() -> int:
    """The terminal's width in columns, or 80 when there is no terminal (e.g. output is piped)."""
    try:
        return os.get_terminal_size().columns
    except OSError:
        return 80


def _non_negative_int(text: str) -> int:
    """argparse type: a whole number, 0 or more."""
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected a whole number, got {text!r}") from None
    if value < 0:
        raise argparse.ArgumentTypeError(f"must be 0 or more, got {value}")
    return value


def _non_negative_float(text: str) -> float:
    """argparse type: any number, 0 or more."""
    try:
        value = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected a number, got {text!r}") from None
    if value < 0:
        raise argparse.ArgumentTypeError(f"must be 0 or more, got {value:g}")
    return value


def _styles_table() -> str:
    """The styles and their descriptions as an aligned table, for --help and --list-styles."""
    rows = [(name, cls.description) for name, cls in REGISTRY.items()]
    rows.append(("mix", "random bursts of every style (default)"))
    width = max(len(name) for name, _ in rows)
    return "\n".join(f"  {name:<{width}}  {desc}" for name, desc in rows)


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser: options in four groups, then styles and examples."""
    p = argparse.ArgumentParser(
        prog=PROG,
        description=DESCRIPTION,
        epilog=EPILOG.format(styles=_styles_table()),
        formatter_class=_HelpFormatter,
        add_help=False,
    )

    what = p.add_argument_group("what to show")
    what.add_argument("-s", "--style", choices=[*REGISTRY, "mix"], default="mix", metavar="STYLE",
                      help="output style: %(choices)s (default: %(default)s)")
    what.add_argument("-f", "--flavor", choices=FLAVORS, default=None, metavar="LANG",
                      help="language for code: %(choices)s (default: random per file)")

    play = p.add_argument_group("playback")
    play.add_argument("-n", "--lines", type=_non_negative_int, default=0, metavar="N",
                      help="stop after N lines (default: 0, run until Ctrl+C)")
    play.add_argument("-r", "--rate", type=_non_negative_float, default=0.0,
                      metavar="CPS", help="type out at CPS characters per second (default: 0, instant)")
    play.add_argument("--seed", type=int, default=None, metavar="N",
                      help="seed the randomness so a run can be repeated exactly")
    play.add_argument("--no-ending", action="store_true",
                      help="on Ctrl+C, quit at once instead of playing CONNECTION TERMINATED")

    look = p.add_argument_group("appearance")
    look.add_argument("-t", "--theme", choices=list(THEMES), default="green", metavar="THEME",
                      help="colour theme: %(choices)s (default: %(default)s)")
    look.add_argument("--no-color", action="store_true", help="plain text, no colour codes")
    look.add_argument("--no-highlight", action="store_true",
                      help="don't pick out keywords like ACCESS GRANTED")

    info = p.add_argument_group("info")
    info.add_argument("-h", "--help", action="help", help="show this help and exit")
    info.add_argument("-V", "--version", action="version", version=f"{PROG} {__version__}",
                      help="show the version and exit")
    info.add_argument("-l", "--list-styles", action="store_true", help="list the styles and exit")
    return p


def make_generator(name: str, rng: random.Random, flavor: str | None) -> Generator:
    """Create the generator for a style. `flavor` only applies to the code style."""
    if name == "code":
        return CodeGenerator(rng, flavor=flavor)
    return REGISTRY[name](rng)


def mixed(rng: random.Random, flavor: str | None = None) -> Iterator[str]:
    """Switch between generators in random-length bursts.

    Each burst aims for 4-15 finished lines, but always completes the unit it's
    in (e.g. a whole function) and never stops mid-animation.
    """
    gens = {name: make_generator(name, rng, flavor).units() for name in REGISTRY}
    names = list(gens)
    while True:
        units = gens[rng.choice(names)]
        target = rng.randint(4, 15)
        count = 0
        for unit in units:
            yield from unit
            count += sum(not isinstance(line, Frame) for line in unit)
            if count >= target and unit and not isinstance(unit[-1], Frame):
                break


def main(argv: list[str] | None = None) -> int:
    """Run gunk and return the exit code.

    0: finished, or the reader of a pipe went away. 130: stopped with Ctrl+C.
    Bad options make argparse exit with code 2 before this returns.
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.list_styles:
        print(_styles_table())
        return 0
    if args.flavor and args.style not in ("code", "mix"):
        parser.error(f"--flavor only applies to the code and mix styles, not {args.style!r}")

    rng = random.Random(args.seed)
    if args.style == "mix":
        stream = mixed(rng, args.flavor)
    else:
        stream = make_generator(args.style, rng, args.flavor).lines()
    if args.lines:
        stream = take_lines(stream, args.lines)

    color = not args.no_color and "NO_COLOR" not in os.environ
    out = Renderer(theme=args.theme, speed=args.rate, color=color,
                   highlight=not args.no_highlight)
    try:
        try:
            for line in stream:
                out.line(line)
        except KeyboardInterrupt:
            out.close()
            if not args.no_ending:
                try:
                    for line in ending(rng):
                        out.line(line)
                except KeyboardInterrupt:  # a second Ctrl+C skips the rest
                    pass
                out.close()
            return 130
        out.close()
    except OSError as exc:
        # Reader went away, e.g. `gunk | head`. Windows reports this as EINVAL.
        if not isinstance(exc, BrokenPipeError) and exc.errno not in (errno.EPIPE, errno.EINVAL):
            raise
        # Point stdout at devnull so Python's exit-time flush doesn't complain.
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, sys.stdout.fileno())
        return 0
    return 0
