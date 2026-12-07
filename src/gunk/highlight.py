"""Keyword highlighting.

Two sources of style marks, merged per line:
  1. Spans a generator attaches to a Text line (e.g. secret bytes in a hex dump,
     comments in code). These win where they overlap.
  2. RULES below: regexes for words that should pop wherever they appear.
"""

from __future__ import annotations

import re

from gunk.generators.logs import DENIALS
from gunk.generators.progress import FAILURES

# ANSI codes per style. The theme colour is re-applied after each span, so
# 'good' and 'dim' stay in the theme colour, only brighter or fainter.
STYLES = {
    "hot": "\033[1;7m",      # bold, reverse video: ACCESS GRANTED
    "alarm": "\033[1;7;91m",  # bold, reverse video in red: CONNECTION TERMINATED
    "bad": "\033[1;91m",     # bold bright red: denials and failures
    "warn": "\033[1;93m",    # bold bright yellow: warnings, trace levels
    "good": "\033[1m",       # bold: success tags
    "secret": "\033[1;97m",  # bold bright white: hidden strings in hex dumps
    "dim": "\033[2m",        # faint: code comments
}


def _words(*words: str) -> str:
    """A regex that matches any of `words` exactly."""
    return "|".join(re.escape(w) for w in words)


# First matching rule wins where rules overlap.
RULES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"CONNECTION TERMINATED"), "alarm"),
    (re.compile(r"ACCESS GRANTED|Key recovered|Key found|\bMATCH\b"), "hot"),
    (re.compile(_words(*DENIALS, *FAILURES, "[-]")), "bad"),
    (re.compile(r"\[!\]|\[WARN\]|Trace at \d+%|Intrusion detection alerted"), "warn"),
    (re.compile(r"\[\+\]|\[ OK \]|\bdone\b|Disconnected\. No trace left\.|Foothold established"),
     "good"),
]


def spans_for(text: str) -> list[tuple[int, int, str]]:
    """All style spans for a line, sorted and non-overlapping."""
    taken: list[tuple[int, int, str]] = list(getattr(text, "spans", ()))
    for pattern, style in RULES:
        for m in pattern.finditer(text):
            s, e = m.span()
            if s != e and all(e <= ts or s >= te for ts, te, _ in taken):
                taken.append((s, e, style))
    return sorted(taken)


def segments(text: str) -> list[tuple[str, str | None]]:
    """Split a line into (chunk, style-or-None) pieces, in order."""
    out: list[tuple[str, str | None]] = []
    pos = 0
    for s, e, style in spans_for(text):
        if s > pos:
            out.append((text[pos:s], None))
        out.append((text[s:e], style))
        pos = e
    if pos < len(text):
        out.append((text[pos:], None))
    return out
