"""Timestamped intrusion-style log output, told as little 'operations'.

Each operation follows a movie arc: recon -> failed attempts -> ACCESS GRANTED
-> a few follow-up actions -> disconnect. Everything is invented; hosts and IPs
come from gunk.vocab's reserved ranges. Timestamps use a simulated clock (not
the real one) so --seed output is reproducible.
"""

from __future__ import annotations

import random
from collections.abc import Iterator

from gunk import vocab
from gunk.generators.base import Generator

SERVICES = {22: "ssh", 23: "telnet", 25: "smtp", 53: "dns", 80: "http", 443: "https",
            1337: "elite", 3306: "mysql", 5900: "vnc", 8080: "http-alt", 31337: "backdoor"}

TECHNIQUES = ["buffer overflow", "SQL injection", "packet spoofing", "handshake replay",
              "credential stuffing", "kernel exploit", "side-channel timing attack",
              "polymorphic payload", "quantum key collision", "firmware downgrade"]

DENIALS = ["ACCESS DENIED", "AUTH FAILED", "CONNECTION REFUSED", "FIREWALL BLOCKED",
           "SIGNATURE MISMATCH", "HANDSHAKE TIMEOUT"]


FILES = ["payroll", "blueprints", "launch_codes", "keys", "dossier", "satellite_ephemeris",
         "project_x", "user_db", "backup", "shadow_ledger"]
DIRS = ["/classified", "/var/secure", "/srv/vault", "/home/admin", "/opt/core", "/mnt/archive"]
EXTS = [".dat", ".db", ".enc", ".tar.gz", ".bin", ".pdf"]

DAEMONS = ["ghostd", "netwatch", "kcryptd", "sentinel", "proxyd", "auditd", "icewall"]
DAEMON_MSGS = ["connection from {ip} accepted", "session opened for user root",
               "integrity check passed", "rule {n} matched, packet dropped",
               "anomaly score {pct}% (threshold 80%)", "rotating keys", "heartbeat OK"]


class LogGenerator(Generator):
    """Yields timestamped log lines, one 'operation' after another."""

    name = "logs"
    description = "scrolling [+] status and intrusion log lines"

    def __init__(self, rng: random.Random) -> None:
        """Start the simulated clock at a random time of day."""
        super().__init__(rng)
        self._ms = rng.randrange(24 * 3600 * 1000)  # simulated clock, ms since midnight
        self._trace = 0  # % the 'target' has traced us; only rises within an operation

    def lines(self) -> Iterator[str]:
        """Yield operations forever, separated by blank lines."""
        while True:
            yield from self._operation()
            yield ""

    # --------------------------------------------------------------- plumbing
    def _stamp(self) -> str:
        """Move the simulated clock on by a few milliseconds and return it as HH:MM:SS.mmm."""
        self._ms = (self._ms + self.rng.randint(3, 900)) % (24 * 3600 * 1000)
        s, ms = divmod(self._ms, 1000)
        m, s = divmod(s, 60)
        h, m = divmod(m, 60)
        return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"

    def _wait(self, seconds: float) -> None:
        """Move the simulated clock forward, e.g. for a long download."""
        self._ms = (self._ms + int(seconds * 1000)) % (24 * 3600 * 1000)

    def _bump_trace(self, low: int, high: int) -> int:
        """Raise the trace level to a random value from `low` to `high` (always up, max 99)."""
        self._trace = min(99, max(self._trace + 1, self.rng.randint(low, high)))
        return self._trace

    def _log(self, tag: str, msg: str) -> str:
        """A timestamped log line: `[time] TAG    message`."""
        return f"[{self._stamp()}] {tag:<6} {msg}"

    def _ok(self, msg: str) -> str:
        """A success line, tagged [+]."""
        return self._log("[+]", msg)

    def _info(self, msg: str) -> str:
        """An information line, tagged [*]."""
        return self._log("[*]", msg)

    def _warn(self, msg: str) -> str:
        """A warning line, tagged [!]."""
        return self._log("[!]", msg)

    def _fail(self, msg: str) -> str:
        """A failure line, tagged [-]."""
        return self._log("[-]", msg)

    # ---------------------------------------------------------------- scenes
    def _operation(self) -> Iterator[str]:
        """One operation: recon, port scan, break-in, 1-3 extra scenes, then disconnect."""
        r = self.rng
        host, ip = vocab.fake_host(r), vocab.fake_ip(r)
        self._trace = 0
        yield from self._recon(host, ip)
        port = yield from self._scan(ip)
        yield from self._breach(port)
        extras = [self._crack, self._exfil, self._chatter, self._pivot]
        for scene in r.sample(extras, r.randint(1, 3)):
            yield from scene()
        yield from self._disconnect()

    def _recon(self, host: str, ip: str) -> Iterator[str]:
        """Resolve the target and route through a chain of proxies."""
        r = self.rng
        yield self._info(f"Resolving {host}...")
        yield self._ok(f"Target acquired: {host} ({ip})")
        hops = r.randint(2, 5)
        yield self._info(f"Routing through {hops} proxies: "
                         + " -> ".join(vocab.fake_ip(r) for _ in range(hops)))

    def _scan(self, ip: str) -> Iterator[str]:
        """Prints a port table; returns the port we'll 'break into'."""
        r = self.rng
        yield self._info(f"Scanning {ip} ({r.randint(1, 65)}k ports)...")
        ports = sorted(r.sample(list(SERVICES), r.randint(3, 6)))
        yield f"{'':15}PORT      STATE     SERVICE"
        open_ports = []
        for port in ports:
            state = r.choices(["open", "filtered", "closed"], weights=[5, 3, 2])[0]
            if state == "open":
                open_ports.append(port)
            yield f"{'':15}{f'{port}/tcp':<10}{state:<10}{SERVICES[port]}"
        if not open_ports:  # always leave a way in -- it's a movie
            open_ports.append(ports[-1])
            yield self._warn(f"No open ports. Forcing {ports[-1]}/tcp via side channel")
        return r.choice(open_ports)

    def _breach(self, port: int) -> Iterator[str]:
        """Failed attempts on `port`, sometimes raising the trace level, then ACCESS GRANTED."""
        r = self.rng
        techniques = r.sample(TECHNIQUES, r.randint(2, 4))
        for tech in techniques[:-1]:
            yield self._info(f"Attempting {tech} on port {port}...")
            yield self._fail(f"{r.choice(DENIALS)} (code 0x{r.randrange(1 << 16):04X})")
            if r.random() < 0.4:
                yield self._warn(f"Intrusion detection alerted. Trace at {self._bump_trace(5, 70)}%")
        yield self._info(f"Retrying with {techniques[-1]}...")
        yield self._ok(f"ACCESS GRANTED: {SERVICES[port]} shell on port {port}")

    def _crack(self) -> Iterator[str]:
        """Crack a hash: a few misses, then the key."""
        r = self.rng
        digest = vocab.fake_hex(r, 16)
        yield self._info(f"Cracking hash {digest}...")
        for _ in range(r.randint(2, 4)):
            yield self._info(f"  trying {vocab.fake_hex(r, 4)}... no match "
                             f"({r.randint(10, 999)}M keys/s)")
        yield self._ok(f"Key found: {'*' * r.randint(8, 16)}")

    def _exfil(self) -> Iterator[str]:
        """Download 1-3 files, moving the clock on by each transfer's time."""
        r = self.rng
        for _ in range(r.randint(1, 3)):
            path = f"{r.choice(DIRS)}/{r.choice(FILES)}{r.choice(EXTS)}"
            size = r.uniform(0.2, 900)
            yield self._info(f"Downloading {path} ({size:.1f} MB)...")
            seconds = size / r.uniform(5, 40)  # MB/s
            self._wait(seconds)
            yield self._ok(f"Transfer complete ({seconds:.1f}s)")

    def _chatter(self) -> Iterator[str]:
        """Background daemon noise from the 'target'."""
        r = self.rng
        for _ in range(r.randint(2, 4)):
            daemon = f"{r.choice(DAEMONS)}[{r.randint(100, 65535)}]"
            msg = r.choice(DAEMON_MSGS).format(ip=vocab.fake_ip(r), n=r.randint(1, 999),
                                               pct=r.randint(10, 99))
            yield self._log("", f"{daemon}: {msg}")

    def _pivot(self) -> Iterator[str]:
        """Move on to another machine inside the target network."""
        r = self.rng
        host = vocab.fake_host(r)
        yield self._info(f"Pivoting to internal node {host}...")
        yield self._info(f"{vocab.gerund(r.choice(vocab.VERBS)).capitalize()} "
                         f"{r.choice(vocab.ADJECTIVES)} {r.choice(vocab.NOUNS)}...")
        yield self._ok(f"Foothold established on {host}")

    def _disconnect(self) -> Iterator[str]:
        """Wrap up: maybe wipe the logs, maybe a near-miss on the trace, then disconnect."""
        r = self.rng
        if r.random() < 0.6:
            yield self._info("Covering tracks: wiping logs...")
        if r.random() < 0.3:
            yield self._warn(f"Trace at {self._bump_trace(90, 99)}%! Cutting connection")
        yield self._ok("Disconnected. No trace left.")
