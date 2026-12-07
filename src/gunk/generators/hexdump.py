"""Hex dumps of made-up 'memory regions' and 'files'.

Bytes are random but seasoned to look interesting: file signatures, zero
padding, filler patterns and readable strings hidden in the noise. Two layouts:
xxd and `hexdump -C` (which folds repeated rows into '*', like the real tool).
"""

from __future__ import annotations

import random
from collections.abc import Callable, Iterator

from gunk import vocab
from gunk.generators.base import Generator, Text, compose

ROW = 16

# (label, signature bytes) shown at the start of 'file' dumps.
SIGNATURES = [
    ("ELF executable", b"\x7fELF\x02\x01\x01\x00"),
    ("PE executable", b"MZ\x90\x00\x03\x00\x00\x00"),
    ("PNG image", b"\x89PNG\r\n\x1a\n"),
    ("ZIP archive", b"PK\x03\x04\x14\x00\x00\x00"),
    ("SQLite database", b"SQLite format 3\x00"),
    ("gzip archive", b"\x1f\x8b\x08\x00\x00\x00\x00\x00"),
]

FILLERS = [bytes.fromhex(h) for h in ("deadbeef", "cafebabe", "feedface", "baadf00d", "0badc0de")]

SECRETS = [
    "TOP SECRET", "EYES ONLY", "ACCESS_GRANTED", "ADMIN_PASS=********", "root:x:0:0:root",
    "-----BEGIN PRIVATE KEY-----", "/etc/shadow", "launch_codes.dat", "KEEP OUT",
    "session_token=", "DO NOT DISTRIBUTE", "override_auth", "uplink.cfg", "BACKDOOR v2.1",
]

REGIONS = ["heap", "stack", "vdso", "anon", ".data", ".bss", "mmap"]
PROCESSES = ["ghostd", "netwatch", "kcryptd", "sentinel", "vaultsvc", "icewall", "authd"]

# bytes.translate table for the text column: printable ASCII as itself, everything else '.'.
_ASCII = bytes(b if 32 <= b < 127 else ord(".") for b in range(256))


class HexdumpGenerator(Generator):
    """Yields hex dumps, one region or file after another."""

    name = "hex"
    description = "hex dumps of memory and files, with secrets in the noise"

    def lines(self) -> Iterator[str]:
        """Yield dumps forever, separated by blank lines."""
        while True:
            yield from self._dump()
            yield ""

    # ----------------------------------------------------------------- a dump
    def _dump(self) -> Iterator[str]:
        """One dump: a header line, the rows, then a summary of the strings found."""
        r = self.rng
        size = r.randrange(8, 48) * ROW
        if r.random() < 0.5:
            label, sig = r.choice(SIGNATURES)
            name = f"{r.choice(['payload', 'dump', 'core', 'cache', 'vault', 'blob'])}_{r.randint(1, 99):02d}.bin"
            yield f"[*] Reading {name} ({size} bytes): {label}"
            data, found, secret = self._fill(size, start=sig)
            base = 0
        else:
            proc = r.choice(PROCESSES)
            base = r.randrange(0x7F00_0000_0000, 0x7FFF_FFFF_F000) & ~0xFFF
            yield (f"[*] Dumping {r.choice(REGIONS)} of {proc} (pid {r.randint(100, 65535)}) "
                   f"at 0x{base:012x}, {size} bytes")
            data, found, secret = self._fill(size)

        layout = self._hexdump_c if r.random() < 0.5 else self._xxd
        yield from layout(data, base, secret)

        if found:
            shown = ", ".join(f'"{s}"' for s in found[:3])
            yield f"[+] {len(found)} string{'s' * (len(found) != 1)} found: {shown}"
        else:
            yield f"[-] No strings found. Entropy {r.uniform(7.2, 7.99):.2f} bits/byte: encrypted?"

    def _fill(self, size: int, start: bytes = b"") -> tuple[bytes, list[str], set[int]]:
        """Random bytes with interesting chunks dropped in.

        Returns (data, strings placed, indexes of the bytes holding those strings).
        """
        r = self.rng
        buf = bytearray(start)
        found: list[str] = []
        secret: set[int] = set()
        while len(buf) < size:
            roll = r.random()
            if roll < 0.12:  # zero padding, row-aligned so hexdump -C can fold it
                buf += b"\x00" * (-len(buf) % ROW + ROW * r.randint(2, 5))
            elif roll < 0.20:  # filler pattern
                buf += r.choice(FILLERS) * r.randint(2, 8)
            elif roll < 0.32:  # a readable string
                text = r.choice([r.choice(SECRETS), vocab.fake_host(r), vocab.fake_ip(r)])
                found.append(text)
                secret.update(range(len(buf), len(buf) + len(text)))
                buf += text.encode() + b"\x00"
            else:  # noise
                buf += bytes(r.randrange(256) for _ in range(r.randint(8, 48)))
        found = [s for s in found if s.encode() in buf[:size]]
        return bytes(buf[:size]), found, {i for i in secret if i < size}

    # ---------------------------------------------------------------- layouts
    @staticmethod
    def _char(b: int) -> str:
        """How a byte appears in the text column: itself if printable ASCII, otherwise '.'."""
        return chr(b) if 32 <= b < 127 else "."

    def _row(self, address: str, data: bytes, off: int, secret: set[int],
             sep: Callable[[int], str], ascii_open: str, ascii_close: str,
             hex_col: Callable[[bytes], str]) -> Text:
        """One dump row; bytes that hold a hidden string are marked 'secret' in both columns.

        `hex_col` formats a whole row of bytes the way `sep` spaces them out; it is the
        fast path for the many rows that hold no secret and so need no style spans.
        """
        if secret.isdisjoint(range(off, off + ROW)):
            chunk = data[off:off + ROW]
            return Text(f"{address}{hex_col(chunk)}{ascii_open}"
                        f"{chunk.translate(_ASCII).decode('ascii')}{ascii_close}")

        def style(j: int) -> str | None:
            """'secret' if byte `j` of this row is part of a hidden string, else None."""
            return "secret" if off + j in secret else None

        parts: list[tuple[str, str | None]] = [(address, None)]
        for j in range(ROW):
            parts.append((f"{data[off + j]:02x}", style(j)))
            if j < ROW - 1:
                parts.append((sep(j), None))
        parts.append((ascii_open, None))
        parts += [(self._char(data[off + j]), style(j)) for j in range(ROW)]
        parts.append((ascii_close, None))
        return compose(parts)

    def _xxd(self, data: bytes, base: int, secret: set[int]) -> Iterator[str]:
        """Rows in xxd layout: bytes in pairs, then the text column."""
        width = 12 if base else 8
        for off in range(0, len(data), ROW):
            # bytes in pairs: "4d5a 9000 ..."
            yield self._row(f"{base + off:0{width}x}: ", data, off, secret,
                            lambda j: " " if j % 2 else "", "  ", "",
                            lambda chunk: chunk.hex(" ", 2))

    def _hexdump_c(self, data: bytes, base: int, secret: set[int]) -> Iterator[str]:
        """Rows in `hexdump -C` layout: repeated rows fold into '*'; end offset last."""
        width = 12 if base else 8
        prev = None
        folded = False
        for off in range(0, len(data), ROW):
            chunk = data[off:off + ROW]
            if chunk == prev:
                if not folded:
                    yield "*"
                    folded = True
                continue
            prev, folded = chunk, False
            # single bytes, extra gap after the 8th: "4d 5a 90 00 ... 00  77 e3 ..."
            yield self._row(f"{base + off:0{width}x}  ", data, off, secret,
                            lambda j: "  " if j == 7 else " ", "  |", "|",
                            lambda chunk: f"{chunk[:8].hex(' ')}  {chunk[8:].hex(' ')}")
        yield f"{base + len(data):0{width}x}"
