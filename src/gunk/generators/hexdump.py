"""Hex dumps of made-up 'memory regions' and 'files'.

Bytes are random but seasoned to look interesting: file signatures, zero
padding, filler patterns and readable strings hidden in the noise. Two layouts:
xxd and `hexdump -C` (which folds repeated rows into '*', like the real tool).
"""

from __future__ import annotations

import random
from collections.abc import Iterator

from gunk import vocab
from gunk.generators.base import Generator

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


class HexdumpGenerator(Generator):
    """Yields hex dumps, one region or file after another."""

    name = "hex"
    description = "hex dumps of memory and files, with secrets in the noise"

    def lines(self) -> Iterator[str]:
        while True:
            yield from self._dump()
            yield ""

    # ----------------------------------------------------------------- a dump
    def _dump(self) -> Iterator[str]:
        r = self.rng
        size = r.randrange(8, 48) * ROW
        if r.random() < 0.5:
            label, sig = r.choice(SIGNATURES)
            name = f"{r.choice(['payload', 'dump', 'core', 'cache', 'vault', 'blob'])}_{r.randint(1, 99):02d}.bin"
            yield f"[*] Reading {name} ({size} bytes): {label}"
            data, found = self._fill(size, start=sig)
            base = 0
        else:
            proc = r.choice(PROCESSES)
            base = r.randrange(0x7F00_0000_0000, 0x7FFF_FFFF_F000) & ~0xFFF
            yield (f"[*] Dumping {r.choice(REGIONS)} of {proc} (pid {r.randint(100, 65535)}) "
                   f"at 0x{base:012x}, {size} bytes")
            data, found = self._fill(size)

        layout = self._hexdump_c if r.random() < 0.5 else self._xxd
        yield from layout(data, base)

        if found:
            shown = ", ".join(f'"{s}"' for s in found[:3])
            yield f"[+] {len(found)} string{'s' * (len(found) != 1)} found: {shown}"
        else:
            yield f"[-] No strings found. Entropy {r.uniform(7.2, 7.99):.2f} bits/byte: encrypted?"

    def _fill(self, size: int, start: bytes = b"") -> tuple[bytes, list[str]]:
        """Random bytes with interesting chunks dropped in. Returns (data, strings placed)."""
        r = self.rng
        buf = bytearray(start)
        found: list[str] = []
        while len(buf) < size:
            roll = r.random()
            if roll < 0.12:  # zero padding, row-aligned so hexdump -C can fold it
                buf += b"\x00" * (-len(buf) % ROW + ROW * r.randint(2, 5))
            elif roll < 0.20:  # filler pattern
                buf += r.choice(FILLERS) * r.randint(2, 8)
            elif roll < 0.32:  # a readable string
                text = r.choice([r.choice(SECRETS), vocab.fake_host(r), vocab.fake_ip(r)])
                found.append(text)
                buf += text.encode() + b"\x00"
            else:  # noise
                buf += bytes(r.randrange(256) for _ in range(r.randint(8, 48)))
        return bytes(buf[:size]), [s for s in found if s.encode() in buf[:size]]

    # ---------------------------------------------------------------- layouts
    @staticmethod
    def _ascii(chunk: bytes) -> str:
        return "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)

    def _xxd(self, data: bytes, base: int) -> Iterator[str]:
        width = 12 if base else 8
        for off in range(0, len(data), ROW):
            chunk = data[off:off + ROW]
            hexpart = " ".join(chunk[i:i + 2].hex() for i in range(0, ROW, 2))
            yield f"{base + off:0{width}x}: {hexpart}  {self._ascii(chunk)}"

    def _hexdump_c(self, data: bytes, base: int) -> Iterator[str]:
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
            left = " ".join(f"{b:02x}" for b in chunk[:8])
            right = " ".join(f"{b:02x}" for b in chunk[8:])
            yield f"{base + off:0{width}x}  {left}  {right}  |{self._ascii(chunk)}|"
        yield f"{base + len(data):0{width}x}"
