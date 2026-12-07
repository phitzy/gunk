"""Word banks and fake identifiers.

Safety: IPs come only from RFC 5737 documentation ranges and hosts use
reserved TLDs (.example / .invalid), so nothing printed points anywhere real.
"""

from __future__ import annotations

import random

VERBS = ["bypass", "inject", "decrypt", "spoof", "trace", "override", "reroute",
         "compile", "upload", "scan", "brute", "patch", "handshake", "unlock"]
NOUNS = ["firewall", "mainframe", "kernel", "proxy", "payload", "socket", "cipher",
         "subnet", "daemon", "node", "buffer", "registry", "uplink", "satellite"]
ADJECTIVES = ["quantum", "encrypted", "rogue", "ghost", "polymorphic", "neural",
              "kernel-level", "zero-day", "black-ice", "recursive"]
TYPES = ["int", "void", "char*", "uint64_t", "byte[]", "socket_t", "handle"]

_DOC_NETS = ["192.0.2", "198.51.100", "203.0.113"]  # RFC 5737
_TLDS = ["example", "invalid"]  # RFC 2606


def fake_ip(rng: random.Random) -> str:
    """A random IP address from the RFC 5737 documentation ranges."""
    return f"{rng.choice(_DOC_NETS)}.{rng.randint(1, 254)}"


def fake_host(rng: random.Random) -> str:
    """A random hostname such as `proxy-07.example`, under a reserved top-level domain."""
    return f"{rng.choice(NOUNS)}-{rng.randint(1, 99):02d}.{rng.choice(_TLDS)}"


def fake_hex(rng: random.Random, n_bytes: int = 16) -> str:
    """`n_bytes` random bytes as a lowercase hex string."""
    return "".join(f"{rng.randrange(256):02x}" for _ in range(n_bytes))


def gerund(verb: str) -> str:
    """bypass -> bypassing, trace -> tracing, scan -> scanning."""
    if verb.endswith("e") and not verb.endswith("ee"):
        return verb[:-1] + "ing"
    if verb == "scan":
        return verb + "ning"
    return verb + "ing"


def identifier(rng: random.Random) -> str:
    """A function-style name such as `bypass_firewall`."""
    # TODO: add camelCase / SCREAMING_CASE variants
    return f"{rng.choice(VERBS)}_{rng.choice(NOUNS)}"
