"""Fake source code in a few flavors (C, Python, assembly).

Syntax-flavored only: it is meant to *look* plausible scrolling past, never to
compile or run. All addresses/hosts come from gunk.vocab's reserved ranges.
"""

from __future__ import annotations

import random
from collections.abc import Iterator

from gunk import vocab
from gunk.generators.base import Generator, Text

INDENT = "    "
MAX_DEPTH = 3

PORTS = [22, 80, 443, 1337, 4444, 8080, 31337]

COMMENTS = [
    "TODO: don't get caught",
    "bypass the second layer of encryption",
    "this should never happen",
    "do NOT touch this",
    "magic number, ask Kev",
    "exception not checked?",
    "disable the trace before they notice",
    "zero-day: still unpatched?",
    "rotate keys every 3 cycles",
    "fallback if the uplink drops",
    "FIXME: race condition here",
    "enhance.",
]


# Marks the gap between two functions: the only places mix mode may cut away.
_BREAK = object()


class CodeGenerator(Generator):
    """Picks a language flavor per 'file' and emits a header plus several functions."""

    name = "code"
    description = "fake source code in C, Python or assembly"

    def __init__(self, rng: random.Random, flavor: str | None = None) -> None:
        """`flavor` is "c", "python" or "asm" to always use that language, or None
        to pick one at random for each file.
        """
        super().__init__(rng)
        self.flavor = flavor  # None = random flavor per file

    def lines(self) -> Iterator[str]:
        """Yield code lines forever, without the break markers that units() uses."""
        for item in self._stream():
            if item is not _BREAK:
                yield item

    def units(self) -> Iterator[list[str]]:
        """One whole function per unit; a file's header travels with its first function."""
        unit: list[str] = []
        for item in self._stream():
            if item is _BREAK:
                yield unit
                unit = []
            else:
                unit.append(item)

    def _stream(self) -> Iterator[str | object]:
        """Every line, plus a _BREAK marker wherever mix mode may switch away."""
        flavors = {"c": self._c_file, "python": self._py_file, "asm": self._asm_file}
        while True:
            flavor = self.flavor or self.rng.choices(list(flavors), weights=[5, 3, 2])[0]
            yield from flavors[flavor]()
            yield ""
            yield _BREAK

    # ------------------------------------------------------------------ helpers
    def _num(self) -> str:
        """A random number literal: decimal or hex, sometimes NULL or -1."""
        r = self.rng
        return r.choice([str(r.randint(0, 255)), f"0x{r.randrange(1 << 16):04X}",
                         f"0x{vocab.fake_hex(r, 4)}", "NULL" if r.random() < 0.1 else "-1"])

    def _var(self) -> str:
        """A random variable name."""
        r = self.rng
        return r.choice(["buf", "key", "sock", "ptr", "ctx", "payload", "hash", "node",
                         "packet", "nonce", "fd", "shard", r.choice(vocab.NOUNS)])

    def _vars(self, n: int) -> list[str]:
        """`n` different variable names, so argument lists have no duplicates."""
        pool = ["buf", "key", "sock", "ptr", "ctx", "payload", "hash", "node",
                "packet", "nonce", "fd", "shard"]
        return self.rng.sample(pool, n)

    def _comment(self, marker: str) -> str:
        """A comment from COMMENTS after the language's comment marker (//, # or ;)."""
        return f"{marker} {self.rng.choice(COMMENTS)}"

    def _commented(self, code: str, marker: str) -> Text:
        """`code` followed by a comment, with the comment marked dim."""
        line = code + self._comment(marker)
        return Text(line, [(len(code), len(line), "dim")])

    # ---------------------------------------------------------------------- C
    def _c_file(self) -> Iterator[str]:
        """One C file: header comment, includes, defines, sometimes a struct, then 1-3 functions."""
        r = self.rng
        yield f"/* {vocab.identifier(r)}.c -- {r.choice(vocab.ADJECTIVES)} {r.choice(vocab.NOUNS)} module */"
        for header in r.sample(["stdio.h", "stdlib.h", "string.h", "stdint.h",
                                "sys/socket.h", "netinet/in.h", "crypt0.h", "ghost/net.h"], r.randint(2, 4)):
            yield f"#include <{header}>"
        yield ""
        for _ in range(r.randint(1, 3)):
            name = f"{r.choice(vocab.NOUNS).upper()}_{r.choice(['KEY', 'MASK', 'PORT', 'MAGIC', 'OFFSET'])}"
            yield f"#define {name:<20} {self._num() if 'PORT' not in name else r.choice(PORTS)}"
        yield ""
        if r.random() < 0.5:
            yield from self._c_struct()
            yield ""
        for i in range(r.randint(1, 3)):
            if i:
                yield _BREAK
            yield from self._c_function()
            yield ""

    def _c_struct(self) -> Iterator[str]:
        """A `typedef struct` with 2-5 fields."""
        r = self.rng
        yield f"typedef struct {{"
        for _ in range(r.randint(2, 5)):
            t = r.choice(["uint8_t", "uint32_t", "uint64_t", "char", "int", "void*"])
            field = self._var()
            suffix = f"[{r.choice([16, 32, 64, 256])}]" if t in ("uint8_t", "char") else ""
            yield f"{INDENT}{t:<10}{field}{suffix};"
        yield f"}} {r.choice(vocab.NOUNS)}_t;"

    def _c_function(self) -> Iterator[str]:
        """A C function: signature, body and return statement."""
        r = self.rng
        args = ", ".join(f"{r.choice(vocab.TYPES)} {v}" for v in self._vars(r.randint(1, 3)))
        yield f"{r.choice(vocab.TYPES)} {vocab.identifier(r)}({args}) {{"
        yield from self._c_block(1)
        yield f"{INDENT}return {self._num()};"
        yield "}"

    def _c_block(self, depth: int) -> Iterator[str]:
        """The statements inside a C block, indented `depth` levels."""
        r = self.rng
        pad = INDENT * depth
        for _ in range(r.randint(2, 5)):
            roll = r.random()
            if depth < MAX_DEPTH and roll < 0.25:
                yield from self._c_control(depth)
            elif roll < 0.35:
                yield self._commented(pad, "//")
            else:
                yield pad + self._c_statement()

    def _c_control(self, depth: int) -> Iterator[str]:
        """A for, while, if or if-else block, with a nested block inside."""
        r = self.rng
        pad = INDENT * depth
        v = self._var()
        kind = r.choice(["for", "while", "if", "if-else"])
        if kind == "for":
            yield f"{pad}for (int i = 0; i < {r.choice(['len', 'sizeof(' + v + ')', str(r.randint(8, 4096))])}; i++) {{"
        elif kind == "while":
            yield f"{pad}while (!{vocab.identifier(r)}({v})) {{"
        else:
            yield f"{pad}if ({v} {r.choice(['==', '!=', '>', '&'])} 0x{r.randrange(1, 1 << 16):04X}) {{"
        yield from self._c_block(depth + 1)
        if kind == "if-else":
            yield f"{pad}}} else {{"
            yield from self._c_block(depth + 1)
        yield f"{pad}}}"

    def _c_statement(self) -> str:
        """One line of C: a call, assignment, memcpy, printf and so on."""
        r = self.rng
        v, w = self._vars(2)
        return r.choice([
            f"{vocab.identifier(r)}({v}, {self._num()});",
            f'{v} = connect_to("{vocab.fake_ip(r)}", {r.choice(PORTS)});',
            f"{v}[i] ^= {w}[i % {r.choice([8, 16, 32])}];",
            f"memcpy({v}, {w}, {r.choice([16, 32, 64, 128])});",
            f"{v} = ({r.choice(['uint8_t*', 'uint64_t', 'char*', 'size_t'])}){w} + {r.randint(1, 255)};",
            f'printf("[*] {vocab.gerund(r.choice(vocab.VERBS))} {r.choice(vocab.NOUNS)}...\\n");',
            f"{v} = rot{r.randint(3, 47)}({w}) << {r.randint(1, 7)};",
            f'resolve("{vocab.fake_host(r)}", &{v});',
        ])

    # ----------------------------------------------------------------- Python
    def _py_file(self) -> Iterator[str]:
        """One Python file: shebang, docstring, imports, constants, then 1-3 functions."""
        r = self.rng
        yield "#!/usr/bin/env python3"
        yield f'"""{r.choice(vocab.ADJECTIVES).capitalize()} {r.choice(vocab.NOUNS)} toolkit."""'
        for mod in r.sample(["socket", "struct", "hashlib", "itertools", "base64",
                             "ghostnet", "quantumcrypt", "zlib"], r.randint(2, 4)):
            yield f"import {mod}"
        yield ""
        yield f"TARGET = ({vocab.fake_ip(r)!r}, {r.choice(PORTS)})"
        yield f"KEY = bytes.fromhex({vocab.fake_hex(r, 12)!r})"
        for i in range(r.randint(1, 3)):
            if i:
                yield _BREAK
            yield ""
            yield ""
            yield from self._py_function()

    def _py_function(self) -> Iterator[str]:
        """A Python function: def line, sometimes a docstring, body and return."""
        r = self.rng
        args = ", ".join(self._vars(r.randint(1, 3)))
        yield f"def {vocab.identifier(r)}({args}):"
        if r.random() < 0.5:
            yield f'{INDENT}"""{vocab.gerund(r.choice(vocab.VERBS)).capitalize()} the {r.choice(vocab.NOUNS)}."""'
        yield from self._py_block(1)
        yield f"{INDENT}return {self._var()}"

    def _py_block(self, depth: int) -> Iterator[str]:
        """The statements inside a Python block, indented `depth` levels."""
        r = self.rng
        pad = INDENT * depth
        for _ in range(r.randint(2, 4)):
            roll = r.random()
            if depth < MAX_DEPTH and roll < 0.25:
                header = r.choice([
                    f"for {self._var()} in range({r.randint(4, 1024)}):",
                    f"while not {vocab.identifier(r)}({self._var()}):",
                    f"if {self._var()} {r.choice(['==', '!=', 'is not'])} {r.choice(['None', 'KEY', '0'])}:",
                    f"with {vocab.identifier(r)}(TARGET) as {self._var()}:",
                    "try:",
                ])
                yield pad + header
                yield from self._py_block(depth + 1)
                if header == "try:":
                    yield f"{pad}except {r.choice(['TimeoutError', 'ConnectionResetError', 'PermissionError'])}:"
                    yield f"{pad}{INDENT}{vocab.identifier(r)}()"
            elif roll < 0.35:
                yield self._commented(pad, "#")
            else:
                yield pad + self._py_statement()

    def _py_statement(self) -> str:
        """One line of Python: an assignment, XOR, hash, print and so on."""
        r = self.rng
        v, w = self._vars(2)
        return r.choice([
            f"{v} = {vocab.identifier(r)}({w}, key=KEY)",
            f"{v} = bytes(b ^ k for b, k in zip({w}, KEY))",
            f"{v} = hashlib.sha256({w}).hexdigest()[:{r.choice([8, 16, 32])}]",
            f'print(f"[+] {vocab.gerund(r.choice(vocab.VERBS))} {{{v}}}...")',
            f"{v} = struct.pack('<{r.choice(['I', 'Q', 'HH', 'IQ'])}', {self._num()})",
            f'{v} = resolve("{vocab.fake_host(r)}")',
            f"{v}.{r.choice(vocab.VERBS)}({w}, retries={r.randint(1, 9)})",
        ])

    # --------------------------------------------------------------- Assembly
    def _asm_file(self) -> Iterator[str]:
        """One assembly file: header, then 2-4 labelled blocks, each ending in ret."""
        r = self.rng
        yield f"; {vocab.identifier(r)}.asm"
        yield "section .text"
        yield f"global _{vocab.identifier(r)}"
        yield ""
        regs = ["rax", "rbx", "rcx", "rdx", "rsi", "rdi", "r8", "r9", "r12"]
        for i in range(r.randint(2, 4)):
            if i:
                yield _BREAK
            label = vocab.identifier(r)
            yield f"_{label}:"
            for _ in range(r.randint(3, 8)):
                a, b = r.sample(regs, 2)
                op = r.choice([
                    f"mov     {a}, {b}",
                    f"mov     {a}, 0x{vocab.fake_hex(r, 4)}",
                    f"xor     {a}, {a}",
                    f"xor     {a}, {b}",
                    f"add     {a}, {r.randint(1, 64)}",
                    f"shl     {a}, {r.randint(1, 7)}",
                    f"cmp     {a}, {b}",
                    f"push    {a}",
                    f"pop     {a}",
                    f"lea     {a}, [{b}+{r.randint(1, 255)}]",
                    f"call    _{vocab.identifier(r)}",
                    f"jnz     _{label}",
                ])
                line = f"{INDENT}{op}"
                yield self._commented(f"{line:<32}", ";") if r.random() < 0.2 else line
            yield f"{INDENT}ret"
            yield ""
